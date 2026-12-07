#!/usr/bin/env python3
"""Restore StopTag realm state from a JSON snapshot (see scripts/export_state.py).

Run AFTER a private re-upload of the same package path, when the package
globals were reset. Re-grants the roles and re-registers the assets,
driving each asset back to its snapshotted status as far as the realm
allows.

Maintenance window (required): stop ALL writes (admin, desk, maintainer,
inspector and borrowers) and drain pending transactions BEFORE the final
export, and keep them stopped through the re-upload, this restore and
verification. The restore refuses to run without --confirm-maintenance.
A snapshot is only valid if nothing was written after it was exported;
if an asset was issued after the export, restoring the snapshot would
silently lose that checkout.

Staging desk: while the restore runs, the desk role is held by the admin
(a staging desk controlled by the migration operator). Assets are
registered and driven to their target statuses with the staging desk,
so the operational desk cannot issue an asset while its hold or repair
is being restored. The snapshotted operational desk is installed with
ConfigureRoles only after every asset is restored. Cleanup tries to put
it back even if the restore fails midway, but a failed restore can still
leave an asset AVAILABLE or HELD before its target transition; keep
writes stopped until recovery and verification complete.

Repair attestation: a REPAIR_RECORDED asset is only restored when the
snapshot's repairer is the snapshot's maintainer, so the repair is
reattested under the same identity. If the repairer changed roles (for
example the old maintainer is now the inspector), the restore REFUSES
that asset instead of reattesting the repair under a different key,
which would let the original repairer clear their own repair.

Key requirements: the operator keybase must contain the admin key
selected by --admin-key, with an address matching the snapshot admin.
When any snapshot asset is REPAIR_RECORDED, it must also contain the
maintainer key selected by --maintainer-key, with an address matching
the snapshot maintainer. These keys are checked before even the dry-run
chain starts, and each must sign an offline dummy transaction with
STOPTAG_KEY_PASSWORD (broadcasting nothing) before any restore proceeds.

What it CANNOT restore (honest limitation): revision numbers (a freshly
registered asset starts at revision 1) and the transition history (the
new package starts with an empty history). The snapshot keeps the old
revisions and history as evidence; they are not restorable on-chain.

The restore is idempotent where the realm allows it: if the package is
already initialized, roles are re-applied with ConfigureRoles; if an
asset is already registered, its live status is checked first and it is
skipped when already at its target status (RegisterAsset is only called
for absent assets). A CHECKED_OUT skip verifies the live borrower, and
a HELD-to-REPAIR_RECORDED rerun verifies that the live fault code
matches the snapshot before signing the repair.

--dry-run validates the whole restore on a disposable local gnodev
chain under the exact target package path (stateful: each step sees the
previous step's state) and broadcasts nothing to Onyx. It is the only
dry-run mode; per-call simulation cannot validate dependent calls,
because a simulated Initialize does not persist for the next
RegisterAsset.

Usage:
    export STOPTAG_KEY_PASSWORD=<redacted>
    python3 scripts/restore_state.py evidence/state-20261207.json --dry-run --confirm-maintenance
    python3 scripts/restore_state.py evidence/state-20261207.json --confirm-maintenance

    The password is only needed to sign; it is read from the environment,
    never from a file in the repository. The dry run needs it too, because
    it signs with the real role keys against the local chain (their
    addresses are premined there).
"""
import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

DEFAULT_PKG = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"
DEFAULT_RPC = "https://rpc.onyx.testnets.gno.land:443"
DEFAULT_CHAINID = "onyx-1"
GAS_WANTED = "30000000"
GAS_FEE = "30000ugnot"
MAX_DEPOSIT = "1500000ugnot"

# Statuses the realm reports; only these four exist (see statusName).
RESTORABLE = {"AVAILABLE", "CHECKED_OUT", "HELD", "REPAIR_RECORDED"}

# Premine per role address on the local dry-run chain (ugnot).
LOCAL_PREMINE = "1000000000000ugnot"


def run(cmd, input_text=None, timeout=90):
    p = subprocess.run(cmd, input=input_text, text=True, capture_output=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def parse_tx_output(out):
    ok = bool(re.search(r"^OK!$", out, re.M))
    txh = (re.search(r"TX HASH:[ \t]*(\S+)", out) or [None, ""])[1]
    gas = (re.search(r"GAS USED:[ \t]*(\d+)", out) or [None, ""])[1]
    err = ""
    if "--= Error =--" in out:
        data = re.findall(r"^\s*Data:\s*(.+)$", out, re.M)
        err = " ".join(x.strip() for x in data)[:500]
        if not err:
            err = out[-500:]
    return ok, txh, gas, err


def parse_qeval(out):
    m = re.search(r'data: \("((?:[^"\\]|\\.)*)" string\)', out, re.S)
    if m:
        return json.loads('"' + m.group(1) + '"')
    m = re.search(r"data: \((-?\d+) int\)", out)
    if m:
        return int(m.group(1))
    raise SystemExit("qeval output parse failed: " + out[-500:])


def qeval(pkg, expr, rpc):
    rc, out = run(["gnokey", "query", "vm/qeval", "--data", f"{pkg}.{expr}", "--remote", rpc])
    if rc != 0:
        raise SystemExit(f"qeval failed for {expr}: {out[-500:]}")
    return parse_qeval(out)


def parse_roles(rendered):
    """Role addresses from Render("")."""
    roles = {}
    for label, key in [("Admin", "admin"), ("Desk", "desk"),
                       ("Maintainer", "maintainer"), ("Inspector", "inspector")]:
        m = re.search(rf"- {label}: `(g1[a-z0-9]+)`", rendered)
        roles[key] = m.group(1) if m else ""
    return roles


def keybase_addresses(home):
    """Key name to address mapping from the operator's gnokey keybase."""
    cmd = ["gnokey", "list"]
    if home:
        cmd += ["-home", home]
    try:
        rc, out = run(cmd)
    except FileNotFoundError:
        raise SystemExit("gnokey is not on PATH; install the pinned toolchain with make toolchain")
    if rc != 0:
        raise SystemExit("could not list the gnokey keybase: " + out[-500:])
    addresses = {}
    for line in out.splitlines():
        m = re.match(r"\s*\d+\.\s+(\S+)\s+\([^)]*\)\s+-\s+addr:\s+(g1[a-z0-9]+)", line)
        if m:
            addresses[m.group(1)] = m.group(2)
    return addresses


def require_key_address(addresses, key_name, flag, role, expected):
    """Fail before any chain write when a required signing key is unusable."""
    actual = addresses.get(key_name)
    if not actual:
        raise SystemExit(
            f"missing {role} signing key {key_name!r} ({flag}) in the gnokey keybase; "
            f"the restore cannot sign {role} transactions. Import the key whose address "
            f"is {expected}, or select its key name with {flag}"
        )
    if actual != expected:
        raise SystemExit(
            f"{role} signing key {key_name!r} ({flag}) has address {actual}, "
            f"but the snapshot {role} is {expected}; import the matching key or "
            f"select the right key name with {flag}"
        )


def required_signing_keys(args, snapshot):
    """Role/key-name pairs the restore must be able to sign with."""
    required = [("admin", args.admin_key)]
    if any(asset.get("status") == "REPAIR_RECORDED" for asset in snapshot["assets"]):
        required.append(("maintainer", args.maintainer_key))
    return required


def unique_signing_keys(args, snapshot):
    """Deduplicated role/key-name pairs for one offline signature per key."""
    deduped = []
    seen = set()
    for role, key_name in required_signing_keys(args, snapshot):
        if key_name not in seen:
            seen.add(key_name)
            deduped.append((role, key_name))
    return deduped


def validate_restore_keys(args, snapshot):
    """Validate required local signing keys before a dry run or live restore."""
    addresses = keybase_addresses(args.home)
    roles = snapshot["roles"]
    flags = {"admin": "--admin-key", "maintainer": "--maintainer-key"}
    for role, key_name in required_signing_keys(args, snapshot):
        require_key_address(addresses, key_name, flags[role], role, roles.get(role, ""))


def validate_restore_signatures(args, snapshot, password):
    """Check offline that the password unlocks every required signing key."""
    with tempfile.TemporaryDirectory(prefix="stoptag-signcheck-") as tmpdir:
        for role, key_name in unique_signing_keys(args, snapshot):
            unsigned = Path(tmpdir, f"{role}-unsigned.json")
            signed = Path(tmpdir, f"{role}-signed.json")
            cmd = ["gnokey", "maketx", "call", key_name]
            if args.home:
                cmd += ["-home", args.home]
            cmd += [
                "-pkgpath", args.pkg, "-func", "Render", "-args", "",
                "-gas-fee", GAS_FEE, "-gas-wanted", GAS_WANTED,
                "-chainid", args.chainid, "-broadcast=false",
            ]
            rc, out = run(cmd)
            if rc != 0:
                raise SystemExit(f"could not compose the offline {role} signing check: " + out[-500:])
            unsigned.write_text(out)
            cmd = ["gnokey", "sign", key_name]
            if args.home:
                cmd += ["-home", args.home]
            cmd += [
                "-insecure-password-stdin", "-tx-path", str(unsigned),
                "-chainid", args.chainid, "-output-document", str(signed),
            ]
            rc, out = run(cmd, input_text=password + "\n")
            if rc != 0:
                raise SystemExit(
                    f"{role} signing key {key_name!r} could not sign with "
                    f"{args.password_env}; check that the password unlocks this key "
                    "before re-uploading the live package"
                )


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class LocalChain:
    """A disposable local gnodev chain for stateful --dry-run validation.

    Starts gnodev with the realm package loaded and the snapshot role
    addresses premined, so the full restore sequence (Initialize,
    RegisterAsset, IssueAsset/PlaceHold/RecordRepair, ConfigureRoles)
    runs for real against local state that persists between calls.
    Nothing is broadcast to Onyx. The chain is killed on exit.
    """

    def __init__(self, realm_dir, repo_root, role_addresses):
        self.realm_dir = Path(realm_dir)
        self.repo_root = Path(repo_root)
        self.role_addresses = sorted({a for a in role_addresses if a})
        self.proc = None
        self.rpc = None
        self.log_path = None

    def __enter__(self):
        if shutil.which("gnodev") is None:
            raise SystemExit("gnodev is not on PATH; source /root/.gno/env.sh first")
        if not os.environ.get("GNOROOT"):
            raise SystemExit("GNOROOT is not set; source /root/.gno/env.sh first")
        port = free_port()
        self.rpc = f"http://127.0.0.1:{port}"
        cmd = ["gnodev", "local", str(self.realm_dir),
               "-chain-id", "dev",
               "-node-rpc-listener", f"127.0.0.1:{port}",
               "-no-web", "-no-watch"]
        for addr in self.role_addresses:
            cmd += ["-add-account", f"{addr}={LOCAL_PREMINE}"]
        log = tempfile.NamedTemporaryFile(prefix="stoptag-gnodev-", suffix=".log",
                                          delete=False, mode="w")
        self.log_path = log.name
        log.close()
        logf = open(self.log_path, "w")
        self.proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT,
                                     cwd=str(self.repo_root))
        deadline = time.time() + 90
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise SystemExit(f"gnodev exited early; see {self.log_path}")
            try:
                with urllib.request.urlopen(self.rpc + "/status", timeout=5) as r:
                    if r.status == 200:
                        print(f"local dry-run chain up at {self.rpc} "
                              f"(package loaded, {len(self.role_addresses)} role account(s) premined)",
                              flush=True)
                        return self.rpc
            except Exception:
                pass
            time.sleep(1)
        self.__exit__(None, None, None)
        raise SystemExit(f"gnodev did not come up within 90s; see {self.log_path}")

    def __exit__(self, exc_type, exc, tb):
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
            self.proc = None
        return False


class Restorer:
    def __init__(self, args, password):
        self.pkg = args.pkg
        self.rpc = args.rpc
        self.chainid = args.chainid
        self.home = args.home
        self.password = password
        self.dry_run = args.dry_run
        self.confirm_maintenance = args.confirm_maintenance
        self.keys = {
            "admin": args.admin_key,
            "desk": args.desk_key,
            "maintainer": args.maintainer_key,
            "inspector": args.inspector_key,
        }
        # Desk key used while restoring. The desk role is staged to the
        # admin during the restore (see ensure_roles), so desk calls are
        # signed with the admin key until the operational desk is installed.
        self.desk_key = self.keys["admin"]
        self.roles = None
        self.staging_installed = False
        self.plan = []  # (note, ok, tx_hash, error) for the summary

    def tx(self, key_name, func, tx_args, note):
        """One realm call. In --dry-run it broadcasts to the local chain."""
        cmd = ["gnokey", "maketx", "call", key_name]
        if self.home:
            cmd += ["-home", self.home]
        cmd += ["-insecure-password-stdin", "-pkgpath", self.pkg, "-func", func]
        for arg in tx_args:
            cmd += ["-args", str(arg)]
        cmd += [
            "-gas-fee", GAS_FEE, "-gas-wanted", GAS_WANTED,
            "-max-deposit", MAX_DEPOSIT, "-chainid", self.chainid, "-remote", self.rpc,
        ]
        rc, out = run(cmd, input_text=self.password + "\n")
        ok, txh, gas, err = parse_tx_output(out)
        mode = "LOCAL" if self.dry_run else "BROADCAST"
        print(f"[{mode}] {note}: {'OK' if ok else 'FAIL'} {txh or err[:120]}", flush=True)
        self.plan.append((note, ok, txh if ok else "", err))
        return ok, txh, err

    def revision(self, asset_id):
        return int(qeval(self.pkg, f'GetAssetRevision("{asset_id}")', self.rpc))

    def status(self, asset_id):
        return qeval(self.pkg, f'GetAssetStatus("{asset_id}")', self.rpc)

    def borrower(self, asset_id):
        page = qeval(self.pkg, f'Render("asset/{asset_id}")', self.rpc)
        m = re.search(r"- Recorded borrower: `(g1[a-z0-9]+)`", page)
        return m.group(1) if m else ""

    def fault_code(self, asset_id):
        page = qeval(self.pkg, f'Render("asset/{asset_id}")', self.rpc)
        m = re.search(r"- Fault code: `(\d+)`", page)
        return int(m.group(1)) if m else 0

    def ensure_roles(self, roles):
        """Initialize a fresh package, or stage the desk on a live one.

        The desk role is staged to the admin address for the duration of
        the restore, so a held or faulty asset is never left AVAILABLE
        under the operational desk. finalize_roles installs the
        snapshotted desk afterwards.
        """
        staging_desk = roles["admin"]
        ok, _, err = self.tx(
            self.keys["admin"], "Initialize",
            [staging_desk, roles["maintainer"], roles["inspector"]],
            "Initialize roles (staging desk = admin)",
        )
        if ok:
            self.staging_installed = True
            return
        if "already initialized" in err:
            # Expected on a live package: drop the failed attempt from the
            # summary and stage the desk instead of initializing.
            self.plan.pop()
            print("package already initialized; staging the desk to admin for the restore", flush=True)
            ok, _, err = self.tx(
                self.keys["admin"], "ConfigureRoles",
                [staging_desk, roles["maintainer"], roles["inspector"]],
                "ConfigureRoles (staging desk = admin)",
            )
            if not ok:
                raise SystemExit("ConfigureRoles (staging) failed: " + err)
            self.staging_installed = True
            return
        raise SystemExit("Initialize failed: " + err)

    def finalize_roles(self, roles):
        """Install operational roles; query/timeout failures propagate to cleanup."""
        if roles["desk"] == roles["admin"]:
            # The staging desk already is the operational desk.
            self.staging_installed = False
            return True
        if not self.staging_installed:
            # A timed-out staging transaction may have committed without the
            # client receiving its result. Reconcile the live role instead of
            # trusting the missing local acknowledgement.
            live_roles = parse_roles(qeval(self.pkg, 'Render("")', self.rpc))
            if live_roles.get("desk") != roles["admin"]:
                return True
            print(
                "detected the staging desk on-chain despite a missing local acknowledgement",
                flush=True,
            )
        ok, _, err = self.tx(
            self.keys["admin"], "ConfigureRoles",
            [roles["desk"], roles["maintainer"], roles["inspector"]],
            "ConfigureRoles (operational desk)",
        )
        if not ok:
            print(
                "WARNING: could not install the operational desk role "
                f"({err}); the package is left with the staging desk "
                "(admin) — fix it with ConfigureRoles before resuming writes",
                file=sys.stderr,
            )
            return False
        self.staging_installed = False
        return True

    def _check_repair_attester(self, asset):
        """Refuse to reattest a repair under a different key.

        The recorded repairer must be the maintainer who will attest it
        (self.roles["maintainer"]), or the original repairer could later
        clear their own repair once they hold the inspector role.
        Called before any transaction for the asset, so a refusal leaves
        nothing behind.
        """
        asset_id = asset["id"]
        repairer = asset.get("repairer") or ""
        maintainer = self.roles["maintainer"]
        if not repairer:
            raise SystemExit(
                f"{asset_id}: REPAIR_RECORDED with no repairer in the snapshot — "
                "cannot verify who attested the repair; refusing to reattest it"
            )
        if repairer != maintainer:
            raise SystemExit(
                f"{asset_id}: repair was attested by {repairer}, but the restore "
                f"would reattest it under the current maintainer {maintainer}; "
                "refusing — reattesting under a different key would let the "
                "original repairer clear their own repair. Rerunning the unchanged "
                "snapshot will refuse again; follow the explicit repair-mismatch "
                "recovery procedure in README 'State migration' using a separate "
                "migration input and temporary role assignment."
            )

    def drive_to(self, asset, target):
        """Drive one AVAILABLE asset to its target status (fresh package path)."""
        asset_id = asset["id"]
        rev = self.revision(asset_id)
        if target == "AVAILABLE":
            return
        fault = asset.get("fault_code") or 1  # action codes must be 1..99
        repair = asset.get("repair_code") or 1
        if target == "CHECKED_OUT":
            borrower = asset.get("borrower")
            if not borrower:
                raise SystemExit(f"{asset_id}: CHECKED_OUT needs a borrower in the snapshot")
            ok, _, err = self.tx(self.desk_key, "IssueAsset", [asset_id, borrower, rev], f"IssueAsset {asset_id} -> {borrower}")
            if not ok:
                raise SystemExit(f"IssueAsset {asset_id} failed: " + err)
        elif target == "HELD":
            ok, _, err = self.tx(self.desk_key, "PlaceHold", [asset_id, rev, fault], f"PlaceHold {asset_id} (fault {fault})")
            if not ok:
                raise SystemExit(f"PlaceHold {asset_id} failed: " + err)
        elif target == "REPAIR_RECORDED":
            ok, _, err = self.tx(self.desk_key, "PlaceHold", [asset_id, rev, fault], f"PlaceHold {asset_id} (fault {fault})")
            if not ok:
                raise SystemExit(f"PlaceHold {asset_id} failed: " + err)
            rev = self.revision(asset_id)
            ok, _, err = self.tx(self.keys["maintainer"], "RecordRepair", [asset_id, rev, repair], f"RecordRepair {asset_id} (repair {repair})")
            if not ok:
                raise SystemExit(f"RecordRepair {asset_id} failed: " + err)
        else:
            raise SystemExit(f"{asset_id}: unknown target status {target!r}")

    def restore_asset(self, asset):
        asset_id = asset["id"]
        target = asset["status"]
        if target not in RESTORABLE:
            raise SystemExit(f"{asset_id}: cannot restore status {target!r} (not a realm status)")
        if target == "REPAIR_RECORDED":
            # Fail fast, before any transaction for this asset: a repair
            # must be reattested under the same identity that attested it.
            self._check_repair_attester(asset)
        # Check registration FIRST. The realm checks the asset cap before
        # the duplicate check, so calling RegisterAsset on a full package
        # fails with "asset limit reached" instead of "asset already
        # registered" and the already-at-target skip is never reached.
        current = self.status(asset_id)
        if current == "unregistered":
            ok, _, err = self.tx(self.keys["admin"], "RegisterAsset", [asset_id], f"RegisterAsset {asset_id}")
            if not ok:
                raise SystemExit(f"RegisterAsset {asset_id} failed: " + err)
            self.drive_to(asset, target)
            return
        print(f"{asset_id} already registered at {current}; target is {target}", flush=True)
        if current == target:
            if target == "CHECKED_OUT":
                expected_borrower = asset.get("borrower") or ""
                live_borrower = self.borrower(asset_id)
                if live_borrower != expected_borrower:
                    raise SystemExit(
                        f"{asset_id}: already CHECKED_OUT to {live_borrower or 'no recorded borrower'}, "
                        f"but the snapshot borrower is {expected_borrower or 'missing'}; refusing to "
                        "treat the checkout as restored"
                    )
            print(f"{asset_id} already at target status; skipping", flush=True)
            return
        if target == "REPAIR_RECORDED" and current == "HELD":
            fault = asset.get("fault_code") or 1
            live_fault = self.fault_code(asset_id)
            if live_fault != fault:
                raise SystemExit(
                    f"{asset_id}: live HELD fault code is {live_fault}, but the snapshot "
                    f"fault code is {fault}; refusing to record a repair against a hold "
                    "that may not belong to this migration"
                )
            repair = asset.get("repair_code") or 1
            rev = self.revision(asset_id)
            ok, _, err = self.tx(
                self.keys["maintainer"], "RecordRepair", [asset_id, rev, repair],
                f"RecordRepair {asset_id} (repair {repair})",
            )
            if not ok:
                raise SystemExit(f"RecordRepair {asset_id} failed: " + err)
            return
        if current != "AVAILABLE":
            raise SystemExit(
                f"{asset_id}: already registered at {current}, cannot drive to "
                f"{target} from there; restore on a fresh re-upload instead"
            )
        self.drive_to(asset, target)

    def verify(self, snapshot):
        """Confirm every asset is at its target status and roles match."""
        for asset in snapshot["assets"]:
            current = self.status(asset["id"])
            if current != asset["status"]:
                raise SystemExit(
                    f"verify failed: {asset['id']} is {current}, expected {asset['status']}"
                )
            if asset["status"] == "CHECKED_OUT":
                expected_borrower = asset.get("borrower") or ""
                live_borrower = self.borrower(asset["id"])
                if live_borrower != expected_borrower:
                    raise SystemExit(
                        f"verify failed: {asset['id']} borrower is {live_borrower or 'missing'}, "
                        f"expected {expected_borrower or 'missing'}"
                    )
        index = qeval(self.pkg, 'Render("")', self.rpc)
        live_roles = parse_roles(index)
        for key in ("admin", "desk", "maintainer", "inspector"):
            if live_roles.get(key) != snapshot["roles"].get(key):
                raise SystemExit(
                    f"verify failed: live {key} role is {live_roles.get(key)}, "
                    f"expected {snapshot['roles'].get(key)}"
                )
        print("verify: all assets at target status and roles match the snapshot", flush=True)

    def _check_maintenance(self, snapshot):
        if not self.confirm_maintenance:
            raise SystemExit(
                "refusing to restore: the maintenance window was not confirmed. "
                "Stop ALL writes (admin, desk, maintainer, inspector and borrowers) "
                "and drain pending transactions BEFORE the final export, keep them "
                "stopped through the re-upload and this restore, and re-run with "
                "--confirm-maintenance. See README 'State migration'."
            )
        height = snapshot.get("export_height")
        if height is not None:
            print(
                f"snapshot was exported at height {height}; writes must have been "
                "stopped since then (any write after the export is lost by the restore)",
                flush=True,
            )

    def _finalize_best_effort(self, roles):
        try:
            self.finalize_roles(roles)
        except (Exception, SystemExit) as exc:
            print(
                "WARNING: could not install the operational desk role during "
                f"cleanup ({exc}); the original restore error or result still "
                "applies — fix the roles with ConfigureRoles before resuming writes",
                file=sys.stderr,
            )

    def run(self, snapshot):
        self.roles = snapshot["roles"]
        self._check_maintenance(snapshot)
        try:
            self.ensure_roles(snapshot["roles"])
            for asset in snapshot["assets"]:
                self.restore_asset(asset)
        finally:
            # Best effort: do not leave the staging desk installed, including
            # when a command timeout escapes as a non-SystemExit exception.
            self._finalize_best_effort(snapshot["roles"])
        self.verify(snapshot)
        print("\nRestore summary:", flush=True)
        for note, ok, txh, err in self.plan:
            print(f"  {'OK  ' if ok else 'FAIL'} {note} {txh or err[:100]}", flush=True)
        failed = [note for note, ok, _, _ in self.plan if not ok]
        if failed:
            raise SystemExit("restore had failing calls: " + ", ".join(failed))
        if self.dry_run:
            print("dry-run complete: all calls executed on a disposable local chain, nothing broadcast to Onyx", flush=True)


def prepare_local_realm(realm_dir, pkg):
    """Copy the realm into a temporary module at the requested package path.

    Initialize derives its required admin from the package path, so a dry run
    must load the realm under the exact target path instead of the repository's
    default namespace.
    """
    match = re.fullmatch(r"gno\.land/r/(g1[a-z0-9]+)/([A-Za-z_][A-Za-z0-9_]*)", pkg)
    if not match:
        raise SystemExit(
            f"dry-run requires an address-namespaced package path like "
            f"gno.land/r/<admin-address>/<package>; got {pkg!r}"
        )
    package_name = match.group(2)
    tmp = tempfile.TemporaryDirectory(prefix="stoptag-realm-")
    dest = Path(tmp.name) / "realm"
    shutil.copytree(realm_dir, dest)

    gnomod = dest / "gnomod.toml"
    text = gnomod.read_text()
    text, count = re.subn(r'^module\s*=\s*"[^"]+"', f'module = "{pkg}"', text, count=1, flags=re.M)
    if count != 1:
        tmp.cleanup()
        raise SystemExit(f"could not update module path in {gnomod}")
    gnomod.write_text(text)

    for source in dest.glob("*.gno"):
        text = source.read_text()
        text, count = re.subn(r"^package\s+\w+", f"package {package_name}", text, count=1, flags=re.M)
        if count != 1:
            tmp.cleanup()
            raise SystemExit(f"could not update package declaration in {source}")
        source.write_text(text)
    return tmp, dest


def main():
    ap = argparse.ArgumentParser(description="Restore StopTag state from a snapshot (see scripts/export_state.py).")
    ap.add_argument("snapshot", help="snapshot JSON file from export_state.py")
    ap.add_argument("--pkg", default=DEFAULT_PKG, help="package path to restore into (default: admin deployment)")
    ap.add_argument("--rpc", default=DEFAULT_RPC, help="Onyx RPC endpoint")
    ap.add_argument("--chainid", default=DEFAULT_CHAINID, help="chain id (default: onyx-1)")
    ap.add_argument("--home", default="", help="gnokey keybase home (default: gnokey default keybase)")
    ap.add_argument("--admin-key", default="stoptag-admin")
    ap.add_argument("--desk-key", default="stoptag-admin")
    ap.add_argument("--maintainer-key", default="stoptag-maintainer")
    ap.add_argument("--inspector-key", default="stoptag-inspector")
    ap.add_argument("--password-env", default="STOPTAG_KEY_PASSWORD",
                    help="env var holding the key password")
    ap.add_argument("--confirm-maintenance", action="store_true",
                    help="confirm writes were stopped before the final export and stayed stopped")
    ap.add_argument("--dry-run", action="store_true",
                    help="validate the whole restore on a disposable local gnodev chain; broadcast nothing to Onyx")
    args = ap.parse_args()

    with open(args.snapshot) as f:
        snapshot = json.load(f)
    if snapshot.get("format") != "stoptag-state-snapshot/1":
        raise SystemExit("not a stoptag-state-snapshot/1 file: " + args.snapshot)
    if snapshot.get("package") != args.pkg:
        print(
            f"warning: snapshot is from {snapshot.get('package')} but restoring into {args.pkg}",
            file=sys.stderr,
        )
    validate_restore_keys(args, snapshot)
    password = os.environ.get(args.password_env, "")
    if not password:
        raise SystemExit(f"set {args.password_env} (the key password) before running")
    validate_restore_signatures(args, snapshot, password)

    if args.dry_run:
        # Stateful dry-run: the whole restore executes for real against a
        # disposable local chain, so dependent calls see prior state. The
        # realm is loaded under the exact requested package path because
        # Initialize derives the admin namespace from that path.
        repo_root = Path(__file__).resolve().parent.parent
        realm_dir = repo_root / "realm" / "stoptag"
        tmp_realm, local_realm_dir = prepare_local_realm(realm_dir, args.pkg)
        role_addresses = [snapshot["roles"].get(k, "") for k in ("admin", "desk", "maintainer", "inspector")]
        with tmp_realm, LocalChain(local_realm_dir, repo_root, role_addresses) as local_rpc:
            args.rpc = local_rpc
            args.chainid = "dev"
            Restorer(args, password).run(snapshot)
    else:
        Restorer(args, password).run(snapshot)


if __name__ == "__main__":
    main()
