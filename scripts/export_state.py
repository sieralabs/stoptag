#!/usr/bin/env python3
"""Export StopTag realm state from a live Onyx package to a JSON snapshot.

Read-only: only ``vm/qeval`` queries (plus one ``/status`` read for the
export height), nothing is broadcast.

Run this BEFORE any private re-upload of the package. A private re-upload
resets the package globals, so the assets, roles, revisions and history are
lost unless a snapshot was taken first. Pair with
``scripts/restore_state.py`` to put the asset set, roles and current
statuses back after the re-upload.

Consistency: every asset is read with a revision-checked protocol
(revision, page, status, revision again). The page is accepted only when
both revision reads match and the page agrees with them, so the borrower
and the status always come from one committed state. A mismatch is
retried a bounded number of times; if the state keeps moving, the export
fails WITHOUT writing a snapshot. A snapshot is also validated before it
is written (a CHECKED_OUT asset must have a borrower, a HELD or
REPAIR_RECORDED asset must have a fault code, a REPAIR_RECORDED asset
must have a repairer), so a bad snapshot is never published.

Maintenance window: stop ALL writes (admin, desk, maintainer, inspector
and borrowers) and drain pending transactions BEFORE the final export,
and keep them stopped through the re-upload and the restore. The snapshot
records the chain height at export time; the restore refuses to run
unless the operator confirms the maintenance window was held.

Usage:
    python3 scripts/export_state.py [--pkg PKG] [--rpc RPC] [--out FILE]
    python3 scripts/export_state.py --out evidence/state-20261207.json
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

DEFAULT_PKG = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"
DEFAULT_RPC = "https://rpc.onyx.testnets.gno.land:443"

MAX_READ_RETRIES = 5
RETRY_DELAY_S = 0.5


def run(cmd, timeout=60):
    p = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def parse_qeval(out):
    """Parse a qeval result into a Python value (str or int)."""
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


def chain_height(rpc):
    """Latest committed block height from the RPC /status endpoint."""
    try:
        with urllib.request.urlopen(rpc.rstrip("/") + "/status", timeout=30) as r:
            data = json.load(r)
        return int(data["result"]["sync_info"]["latest_block_height"])
    except Exception as e:
        raise SystemExit(f"could not read chain height from {rpc}: {e}")


def parse_index(rendered):
    """Asset rows and roles from Render("")."""
    assets = []
    for m in re.finditer(r"\| `([^`]+)` \| ([A-Z_]+) \| (\d+) \| \[status\]\(", rendered):
        assets.append({"id": m.group(1), "status": m.group(2), "revision": int(m.group(3))})
    roles = {}
    for label, key in [("Admin", "admin"), ("Desk", "desk"),
                       ("Maintainer", "maintainer"), ("Inspector", "inspector")]:
        m = re.search(rf"- {label}: `(g1[a-z0-9]+)`", rendered)
        roles[key] = m.group(1) if m else ""
    return assets, roles


def _field(rendered, pattern):
    m = re.search(pattern, rendered)
    return m.group(1) if m else ""


def _int_field(rendered, pattern):
    value = _field(rendered, pattern)
    return int(value) if value else 0


def parse_asset_page(rendered, asset_id):
    """Status, borrower, fault/repair info and history from Render("asset/<id>")."""
    if "asset not found" in rendered:
        raise SystemExit(f"asset {asset_id} is listed in the index but its page says not found")
    history = []
    for m in re.finditer(
        r"\| (\d+) \| ([a-z-]+) \| `(g1[a-z0-9]+)` \| (\d+) \| ([^|]+) \| (\d+) \| (\d+) \|",
        rendered,
    ):
        history.append({
            "revision": int(m.group(1)),
            "transition": m.group(2),
            "actor": m.group(3),
            "height": int(m.group(4)),
            "timestamp": m.group(5).strip(),
            "fault_code": int(m.group(6)),
            "repair_code": int(m.group(7)),
        })
    return {
        "status": _field(rendered, r"- Status: \*\*([A-Z_]+)\*\*"),
        "revision": _int_field(rendered, r"- Revision: `(\d+)`"),
        "updated": _field(rendered, r"- Updated: `([^`]+)`"),
        "borrower": _field(rendered, r"- Recorded borrower: `(g1[a-z0-9]+)`"),
        "fault_code": _int_field(rendered, r"- Fault code: `(\d+)`"),
        "repair_revision": _int_field(rendered, r"- Repair revision: `(\d+)`"),
        "repair_code": _int_field(rendered, r"- Repair code: `(\d+)`"),
        "repairer": _field(rendered, r"- Repair attested by: `(g1[a-z0-9]+)`"),
        "cleared_revision": _int_field(rendered, r"- Cleared repair revision: `(\d+)`"),
        "cleared_by": _field(rendered, r"- Clearance attested by: `(g1[a-z0-9]+)`"),
        "history": history,
    }


def read_asset_consistent(pkg, asset_id, rpc):
    """Read one asset so all fields come from a single committed state.

    Reads revision, page, status, revision again, in that order. The page
    (with borrower, fault/repair info and history) is accepted only when
    both revision reads match and the page agrees with them. A mismatch
    means a transaction committed mid-read, so the attempt is discarded
    and retried. After MAX_READ_RETRIES mismatches the export fails
    without writing a snapshot, instead of publishing a mixed-state row
    (for example CHECKED_OUT with no borrower).
    """
    for attempt in range(1, MAX_READ_RETRIES + 1):
        rev_before = qeval(pkg, f'GetAssetRevision("{asset_id}")', rpc)
        page = qeval(pkg, f'Render("asset/{asset_id}")', rpc)
        detail = parse_asset_page(page, asset_id)
        live_status = qeval(pkg, f'GetAssetStatus("{asset_id}")', rpc)
        rev_after = qeval(pkg, f'GetAssetRevision("{asset_id}")', rpc)
        if (rev_before == rev_after and detail["revision"] == rev_before
                and detail["status"] == live_status):
            detail["id"] = asset_id
            return detail
        print(
            f"warning: {asset_id} read {attempt}/{MAX_READ_RETRIES} mixed two "
            f"states (rev {rev_before} vs {rev_after}); retrying",
            file=sys.stderr,
        )
        time.sleep(RETRY_DELAY_S)
    raise SystemExit(
        f"{asset_id}: could not get a consistent read after {MAX_READ_RETRIES} "
        "attempts; the state is changing — stop all writes and retry the export"
    )


def validate_snapshot(assets):
    """Refuse to publish a snapshot whose rows are internally inconsistent."""
    for a in assets:
        if a["status"] == "CHECKED_OUT" and not a["borrower"]:
            raise SystemExit(
                f"{a['id']}: CHECKED_OUT with no borrower in the snapshot — "
                "refusing to write it; stop all writes and retry the export"
            )
        if a["status"] in ("HELD", "REPAIR_RECORDED") and not a["fault_code"]:
            raise SystemExit(
                f"{a['id']}: {a['status']} with no fault code in the snapshot — "
                "refusing to write it; stop all writes and retry the export"
            )
        if a["status"] == "REPAIR_RECORDED" and not a["repairer"]:
            raise SystemExit(
                f"{a['id']}: REPAIR_RECORDED with no repairer in the snapshot — "
                "refusing to write it; stop all writes and retry the export"
            )


def main():
    ap = argparse.ArgumentParser(description="Export StopTag live state to a JSON snapshot (read-only).")
    ap.add_argument("--pkg", default=DEFAULT_PKG, help="package path to export (default: admin deployment)")
    ap.add_argument("--rpc", default=DEFAULT_RPC, help="Onyx RPC endpoint")
    ap.add_argument("--out", default="-", help="output file, - for stdout")
    args = ap.parse_args()

    index = qeval(args.pkg, 'Render("")', args.rpc)
    index_assets, roles = parse_index(index)
    if not roles.get("admin"):
        raise SystemExit("could not parse roles from the package index; is the package live?")
    height = chain_height(args.rpc)
    assets = []
    for row in index_assets:
        assets.append(read_asset_consistent(args.pkg, row["id"], args.rpc))
    validate_snapshot(assets)

    snapshot = {
        "format": "stoptag-state-snapshot/1",
        "package": args.pkg,
        "exported_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "export_height": height,
        "roles": roles,
        "assets": assets,
    }
    text = json.dumps(snapshot, indent=2) + "\n"
    if args.out == "-":
        print(text, end="")
    else:
        with open(args.out, "w") as f:
            f.write(text)
        print(f"wrote {args.out}: {len(assets)} asset(s) at height {height}, roles {', '.join(k for k in roles if roles[k])}", file=sys.stderr)


if __name__ == "__main__":
    main()
