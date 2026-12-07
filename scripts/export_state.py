#!/usr/bin/env python3
"""Export StopTag realm state from a live Onyx package to a JSON snapshot.

Read-only: only ``vm/qeval`` queries, nothing is broadcast.

Run this BEFORE any private re-upload of the package. A private re-upload
resets the package globals, so the assets, roles, revisions and history are
lost unless a snapshot was taken first. Pair with
``scripts/restore_state.py`` to put the asset set, roles and current
statuses back after the re-upload.

Usage:
    python3 scripts/export_state.py [--pkg PKG] [--rpc RPC] [--out FILE]
    python3 scripts/export_state.py --out evidence/state-20261207.json
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone

DEFAULT_PKG = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"
DEFAULT_RPC = "https://rpc.onyx.testnets.gno.land:443"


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
    assets = []
    for row in index_assets:
        page = qeval(args.pkg, f'Render("asset/{row["id"]}")', args.rpc)
        detail = parse_asset_page(page, row["id"])
        detail["id"] = row["id"]
        # Cross-check the render against the direct queries.
        live_status = qeval(args.pkg, f'GetAssetStatus("{row["id"]}")', args.rpc)
        live_revision = qeval(args.pkg, f'GetAssetRevision("{row["id"]}")', args.rpc)
        if live_status != detail["status"] or live_revision != detail["revision"]:
            print(
                f"warning: {row['id']} render disagrees with direct query "
                f"(render {detail['status']}/{detail['revision']} vs "
                f"query {live_status}/{live_revision}); keeping the query values",
                file=sys.stderr,
            )
            detail["status"] = live_status
            detail["revision"] = live_revision
        assets.append(detail)

    snapshot = {
        "format": "stoptag-state-snapshot/1",
        "package": args.pkg,
        "exported_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "roles": roles,
        "assets": assets,
    }
    text = json.dumps(snapshot, indent=2) + "\n"
    if args.out == "-":
        print(text, end="")
    else:
        with open(args.out, "w") as f:
            f.write(text)
        print(f"wrote {args.out}: {len(assets)} asset(s), roles {', '.join(k for k in roles if roles[k])}", file=sys.stderr)


if __name__ == "__main__":
    main()
