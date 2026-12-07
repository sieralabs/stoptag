#!/usr/bin/env python3
"""Restore StopTag realm state from a JSON snapshot (see scripts/export_state.py).

Run AFTER a private re-upload of the same package path, when the package
globals were reset. Re-grants the roles and re-registers the assets,
driving each asset back to its snapshotted status as far as the realm
allows.

What it CANNOT restore (honest limitation): revision numbers (a freshly
registered asset starts at revision 1) and the transition history (the new
package starts with an empty history). The snapshot keeps the old revisions
and history as evidence; they are not restorable on-chain.

The restore is idempotent where the realm allows it: if the package is
already initialized, roles are re-applied with ConfigureRoles; if an asset
is already registered and already at its target status, it is skipped.
Anything else that does not match fails loudly instead of guessing.

Usage:
    export STOPTAG_KEY_PASSWORD=$(cat /root/.gno/stoptag-keys.pass)
    python3 scripts/restore_state.py evidence/state-20261207.json --dry-run
    python3 scripts/restore_state.py evidence/state-20261207.json

    --dry-run validates every call against the chain with "-simulate only"
    and broadcasts nothing. Without it, the calls are broadcast for real.
    The password is only needed to sign; it is read from the environment,
    never from a file in the repository.
"""
import argparse
import json
import os
import re
import subprocess
import sys

DEFAULT_PKG = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"
DEFAULT_RPC = "https://rpc.onyx.testnets.gno.land:443"
GAS_WANTED = "30000000"
GAS_FEE = "30000ugnot"
MAX_DEPOSIT = "1500000ugnot"

# Statuses the realm reports; only these four exist (see statusName).
RESTORABLE = {"AVAILABLE", "CHECKED_OUT", "HELD", "REPAIR_RECORDED"}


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


class Restorer:
    def __init__(self, args, password):
        self.pkg = args.pkg
        self.rpc = args.rpc
        self.home = args.home
        self.password = password
        self.dry_run = args.dry_run
        self.keys = {
            "admin": args.admin_key,
            "desk": args.desk_key,
            "maintainer": args.maintainer_key,
            "inspector": args.inspector_key,
        }
        self.plan = []  # (note, ok, tx_hash, error) for the summary

    def tx(self, role, func, tx_args, note):
        """One realm call. In --dry-run it is validated with -simulate only."""
        cmd = ["gnokey", "maketx", "call", self.keys[role]]
        if self.home:
            cmd += ["-home", self.home]
        cmd += ["-insecure-password-stdin", "-pkgpath", self.pkg, "-func", func]
        for arg in tx_args:
            cmd += ["-args", str(arg)]
        cmd += [
            "-gas-fee", GAS_FEE, "-gas-wanted", GAS_WANTED,
            "-max-deposit", MAX_DEPOSIT, "-chainid", "onyx-1", "-remote", self.rpc,
        ]
        if self.dry_run:
            cmd += ["-simulate", "only"]
        rc, out = run(cmd, input_text=self.password + "\n")
        ok, txh, gas, err = parse_tx_output(out)
        mode = "SIMULATE" if self.dry_run else "BROADCAST"
        print(f"[{mode}] {note}: {'OK' if ok else 'FAIL'} {txh or err[:120]}", flush=True)
        self.plan.append((note, ok, txh if ok else "", err))
        return ok, txh, err

    def revision(self, asset_id):
        return int(qeval(self.pkg, f'GetAssetRevision("{asset_id}")', self.rpc))

    def status(self, asset_id):
        return qeval(self.pkg, f'GetAssetStatus("{asset_id}")', self.rpc)

    def ensure_roles(self, roles):
        """Initialize a fresh package; re-apply roles if already initialized."""
        ok, _, err = self.tx(
            "admin", "Initialize",
            [roles["desk"], roles["maintainer"], roles["inspector"]],
            "Initialize roles",
        )
        if ok:
            return
        if "already initialized" in err:
            # Expected on a live package: drop the failed attempt from the
            # summary and fall back to re-applying the roles instead.
            self.plan.pop()
            print("package already initialized; re-applying roles with ConfigureRoles", flush=True)
            ok, _, err = self.tx(
                "admin", "ConfigureRoles",
                [roles["desk"], roles["maintainer"], roles["inspector"]],
                "ConfigureRoles",
            )
            if not ok:
                raise SystemExit("ConfigureRoles failed: " + err)
            return
        raise SystemExit("Initialize failed: " + err)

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
            ok, _, err = self.tx("desk", "IssueAsset", [asset_id, borrower, rev], f"IssueAsset {asset_id} -> {borrower}")
            if not ok:
                raise SystemExit(f"IssueAsset {asset_id} failed: " + err)
        elif target == "HELD":
            ok, _, err = self.tx("desk", "PlaceHold", [asset_id, rev, fault], f"PlaceHold {asset_id} (fault {fault})")
            if not ok:
                raise SystemExit(f"PlaceHold {asset_id} failed: " + err)
        elif target == "REPAIR_RECORDED":
            ok, _, err = self.tx("desk", "PlaceHold", [asset_id, rev, fault], f"PlaceHold {asset_id} (fault {fault})")
            if not ok:
                raise SystemExit(f"PlaceHold {asset_id} failed: " + err)
            rev = self.revision(asset_id)
            ok, _, err = self.tx("maintainer", "RecordRepair", [asset_id, rev, repair], f"RecordRepair {asset_id} (repair {repair})")
            if not ok:
                raise SystemExit(f"RecordRepair {asset_id} failed: " + err)
        else:
            raise SystemExit(f"{asset_id}: unknown target status {target!r}")

    def restore_asset(self, asset):
        asset_id = asset["id"]
        target = asset["status"]
        if target not in RESTORABLE:
            raise SystemExit(f"{asset_id}: cannot restore status {target!r} (not a realm status)")
        ok, _, err = self.tx("admin", "RegisterAsset", [asset_id], f"RegisterAsset {asset_id}")
        if not ok:
            if "asset already registered" in err:
                # Expected when re-running against a live package: drop the
                # failed attempt from the summary and check the live status.
                self.plan.pop()
                current = self.status(asset_id)
                print(f"{asset_id} already registered at {current}; target is {target}", flush=True)
                if current == target:
                    print(f"{asset_id} already at target status; skipping", flush=True)
                    return
                if current != "AVAILABLE":
                    raise SystemExit(
                        f"{asset_id}: already registered at {current}, cannot drive to "
                        f"{target} from there; restore on a fresh re-upload instead"
                    )
                self.drive_to(asset, target)
                return
            raise SystemExit(f"RegisterAsset {asset_id} failed: " + err)
        self.drive_to(asset, target)

    def run(self, snapshot):
        self.ensure_roles(snapshot["roles"])
        for asset in snapshot["assets"]:
            self.restore_asset(asset)
        print("\nRestore summary:", flush=True)
        for note, ok, txh, err in self.plan:
            print(f"  {'OK  ' if ok else 'FAIL'} {note} {txh or err[:100]}", flush=True)
        failed = [note for note, ok, _, _ in self.plan if not ok]
        if failed:
            raise SystemExit("restore had failing calls: " + ", ".join(failed))
        if self.dry_run:
            print("dry-run complete: all calls validated with -simulate only, nothing broadcast", flush=True)


def main():
    ap = argparse.ArgumentParser(description="Restore StopTag state from a snapshot (see scripts/export_state.py).")
    ap.add_argument("snapshot", help="snapshot JSON file from export_state.py")
    ap.add_argument("--pkg", default=DEFAULT_PKG, help="package path to restore into (default: admin deployment)")
    ap.add_argument("--rpc", default=DEFAULT_RPC, help="Onyx RPC endpoint")
    ap.add_argument("--home", default="", help="gnokey keybase home (default: gnokey default keybase)")
    ap.add_argument("--admin-key", default="stoptag-admin")
    ap.add_argument("--desk-key", default="stoptag-admin")
    ap.add_argument("--maintainer-key", default="stoptag-maintainer")
    ap.add_argument("--inspector-key", default="stoptag-inspector")
    ap.add_argument("--password-env", default="STOPTAG_KEY_PASSWORD",
                    help="env var holding the key password")
    ap.add_argument("--dry-run", action="store_true",
                    help="validate every call with -simulate only; broadcast nothing")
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
    password = os.environ.get(args.password_env, "")
    if not password:
        raise SystemExit(f"set {args.password_env} (the key password) before running")
    Restorer(args, password).run(snapshot)


if __name__ == "__main__":
    main()
