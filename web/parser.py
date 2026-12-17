"""Parsers for StopTag Gno realm Render() markdown outputs."""

from __future__ import annotations

import re
from typing import Any


ASSET_ID_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9-]{1,22}[a-zA-Z0-9]", re.ASCII)

_INDEX_ROW_RE = re.compile(
    r"^\|\s*`(?P<id>[^`]+)`\s*\|\s*(?P<status>[A-Z_]+)\s*\|\s*(?P<revision>\d{1,12})\s*\|\s*\[[^\]]*\]\((?P<path>[^)]+)\)\s*\|$"
)
_ROLE_LINE_RE = re.compile(
    r"^-\s*(?P<role>Admin|Desk|Maintainer|Inspector):\s*`(?P<addr>[^`]*)`$"
)

_ASSET_HEADER_RE = re.compile(r"^#\s*StopTag asset\s+`(?P<id>[^`]+)`$")
_STATUS_RE = re.compile(r"^-\s*Status:\s*\*\*(?P<status>[A-Z_]+)\*\*$")
_REVISION_RE = re.compile(r"^-\s*Revision:\s*`(?P<rev>\d{1,12})`$")
_UPDATED_RE = re.compile(
    r"^-\s*Updated:\s*`(?P<ts>[^`]+)`\s+at height\s+`(?P<height>\d{1,12})`$"
)
_BORROWER_RE = re.compile(r"^-\s*Recorded borrower:\s*`(?P<addr>[^`]+)`$")
_FAULT_CODE_RE = re.compile(r"^-\s*Fault code:\s*`(?P<code>\d{1,12})`$")
_REPAIR_REV_RE = re.compile(r"^-\s*Repair revision:\s*`(?P<rev>\d{1,12})`$")
_REPAIR_CODE_RE = re.compile(r"^-\s*Repair code:\s*`(?P<code>\d{1,12})`$")
_REPAIRER_RE = re.compile(r"^-\s*Repair attested by:\s*`(?P<addr>[^`]+)`$")
_CLEARED_REV_RE = re.compile(r"^-\s*Cleared repair revision:\s*`(?P<rev>\d{1,12})`$")
_CLEARED_BY_RE = re.compile(r"^-\s*Clearance attested by:\s*`(?P<addr>[^`]+)`$")

_HISTORY_ROW_RE = re.compile(
    r"^\|\s*(?P<revision>\d{1,12})\s*\|\s*(?P<transition>[^|]+?)\s*\|\s*`(?P<actor>[^`]+)`\s*\|\s*(?P<height>\d{1,12})\s*\|\s*(?P<timestamp>[^|]+?)\s*\|\s*(?P<fault>\d{1,12})\s*\|\s*(?P<repair>\d{1,12})\s*\|$"
)


def is_valid_asset_id(asset_id: str) -> bool:
    """Validate asset ID against realm bounds: 3-24 alnum/hyphen chars, alnum ends."""
    return isinstance(asset_id, str) and ASSET_ID_RE.fullmatch(asset_id) is not None


def parse_index_markdown(markdown: str) -> dict[str, Any]:
    """Parse renderIndex() markdown from the StopTag realm."""
    assets: list[dict[str, Any]] = []
    roles: dict[str, str] = {
        "admin": "",
        "desk": "",
        "maintainer": "",
        "inspector": "",
    }

    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        row_match = _INDEX_ROW_RE.match(line)
        if row_match:
            assets.append(
                {
                    "id": row_match.group("id"),
                    "status": row_match.group("status"),
                    "revision": int(row_match.group("revision")),
                    "path": row_match.group("path"),
                }
            )
            continue
        role_match = _ROLE_LINE_RE.match(line)
        if role_match:
            roles[role_match.group("role").lower()] = role_match.group("addr")

    return {"assets": assets, "roles": roles}


def parse_asset_markdown(
    markdown: str,
    asset_id: str | None = None,
) -> dict[str, Any] | None:
    """Parse renderAsset() markdown from the StopTag realm, or None if not found."""
    stripped = markdown.lstrip("\ufeff").strip()
    if not stripped or stripped.startswith("# StopTag asset not found"):
        return None

    parsed_id: str | None = None
    status = "UNKNOWN"
    revision = 0
    updated_at: str | None = None
    updated_height: int | None = None
    borrower: str | None = None
    fault_code: int | None = None
    repair_revision: int | None = None
    repair_code: int | None = None
    repairer: str | None = None
    cleared_revision: int | None = None
    cleared_by: str | None = None
    history: list[dict[str, Any]] = []

    in_history = False
    for raw_line in stripped.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line == "## Recent transitions":
            in_history = True
            continue

        if in_history:
            hist_match = _HISTORY_ROW_RE.match(line)
            if hist_match:
                history.append(
                    {
                        "revision": int(hist_match.group("revision")),
                        "transition": hist_match.group("transition").strip(),
                        "actor": hist_match.group("actor"),
                        "height": int(hist_match.group("height")),
                        "timestamp": hist_match.group("timestamp").strip(),
                        "fault_code": int(hist_match.group("fault")),
                        "repair_code": int(hist_match.group("repair")),
                    }
                )
            continue

        if m := _ASSET_HEADER_RE.match(line):
            parsed_id = m.group("id")
        elif m := _STATUS_RE.match(line):
            status = m.group("status")
        elif m := _REVISION_RE.match(line):
            revision = int(m.group("rev"))
        elif m := _UPDATED_RE.match(line):
            updated_at = m.group("ts")
            updated_height = int(m.group("height"))
        elif m := _BORROWER_RE.match(line):
            borrower = m.group("addr")
        elif m := _FAULT_CODE_RE.match(line):
            fault_code = int(m.group("code"))
        elif m := _REPAIR_REV_RE.match(line):
            repair_revision = int(m.group("rev"))
        elif m := _REPAIR_CODE_RE.match(line):
            repair_code = int(m.group("code"))
        elif m := _REPAIRER_RE.match(line):
            repairer = m.group("addr")
        elif m := _CLEARED_REV_RE.match(line):
            cleared_revision = int(m.group("rev"))
        elif m := _CLEARED_BY_RE.match(line):
            cleared_by = m.group("addr")

    if not parsed_id or status == "UNKNOWN" or revision <= 0:
        return None
    if asset_id is not None and parsed_id != asset_id:
        return None

    if cleared_revision is not None and repairer is None:
        for h in history:
            if h["revision"] == cleared_revision and h["transition"] == "repair-recorded":
                repairer = h["actor"]
                if h["repair_code"]:
                    repair_code = h["repair_code"]
                if repair_revision is None:
                    repair_revision = cleared_revision
                break

    distinct_clearance: bool | None = None
    if repairer and cleared_by:
        distinct_clearance = (
            repairer != cleared_by
            and repair_revision is not None
            and cleared_revision == repair_revision
        )

    return {
        "id": parsed_id,
        "status": status,
        "revision": revision,
        "updated_at": updated_at,
        "updated_height": updated_height,
        "borrower": borrower,
        "fault_code": fault_code,
        "repair_revision": repair_revision,
        "repair_code": repair_code,
        "repairer": repairer,
        "cleared_revision": cleared_revision,
        "cleared_by": cleared_by,
        "distinct_clearance": distinct_clearance,
        "history": history,
    }
