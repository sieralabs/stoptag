"""Unit and integration tests for StopTag Live QR Desk (stdlib only)."""

from __future__ import annotations

import base64
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, unquote, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from web.parser import is_valid_asset_id, parse_asset_markdown, parse_index_markdown
from web.qr import (
    _ALIGNMENT_CENTERS,
    _GF_EXP,
    _GF_LOG,
    _MASK_FUNCS,
    _SPECS,
    _bch_format,
    _bch_version,
    _build_base_matrix,
    _gf_mul,
    encode_qr_matrix,
    render_qr_svg,
)
from web.server import Config, DeskService, RpcUnavailableError, _serialize_bootstrap_json, create_server


ADMIN_ADDR = "g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq"
DESK_ADDR = "g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq"
MAINT_ADDR = "g1p7p9u0rwqq9wa2sj24p2let53enzeeqljrw8f5"
INSP_ADDR = "g15dy5znymt7pz3qf3w7vhjrtng0lkyy4phumgs2"
BORROWER_ADDR = "g1pfjj5w3jeafx2succp6zregq7mccs86e4w7uqs"
PKG_PATH = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"

SAMPLE_INDEX_MD = f"""# StopTag equipment desk

Shared-equipment checkout state. A fault hold blocks reissue until a different authorized inspector clears the exact repair revision.

| Asset | Status | Revision | QR status path |
|---|---:|---:|---|
| `AV-TRIPOD-01` | AVAILABLE | 1 | [status](/r/{ADMIN_ADDR}/stoptagapp:asset/AV-TRIPOD-01) |
| `SONY-FX3-02` | CHECKED_OUT | 2 | [status](/r/{ADMIN_ADDR}/stoptagapp:asset/SONY-FX3-02) |
| `DRILL-03` | HELD | 3 | [status](/r/{ADMIN_ADDR}/stoptagapp:asset/DRILL-03) |
| `MIC-04` | REPAIR_RECORDED | 4 | [status](/r/{ADMIN_ADDR}/stoptagapp:asset/MIC-04) |
| `SCOPE-05` | AVAILABLE | 5 | [status](/r/{ADMIN_ADDR}/stoptagapp:asset/SCOPE-05) |

## Roles

- Admin: `{ADMIN_ADDR}`
- Desk: `{DESK_ADDR}`
- Maintainer: `{MAINT_ADDR}`
- Inspector: `{INSP_ADDR}`
"""

SAMPLE_ASSETS_MD = {
    "AV-TRIPOD-01": f"""# StopTag asset `AV-TRIPOD-01`

- Status: **AVAILABLE**
- Revision: `1`
- Updated: `2026-12-07T07:15:01Z` at height `1684142`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 1 | registered | `{ADMIN_ADDR}` | 1684142 | 2026-12-07T07:15:01Z | 0 | 0 |
""",
    "SONY-FX3-02": f"""# StopTag asset `SONY-FX3-02`

- Status: **CHECKED_OUT**
- Revision: `2`
- Updated: `2026-12-17T09:40:31Z` at height `1921503`
- Recorded borrower: `{BORROWER_ADDR}`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 2 | issued | `{DESK_ADDR}` | 1921503 | 2026-12-17T09:40:31Z | 0 | 0 |
| 1 | registered | `{ADMIN_ADDR}` | 1921501 | 2026-12-17T09:40:25Z | 0 | 0 |
""",
    "DRILL-03": f"""# StopTag asset `DRILL-03`

- Status: **HELD**
- Revision: `3`
- Updated: `2026-12-17T09:42:00Z` at height `1921528`
- Fault code: `11`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 3 | fault-returned | `{BORROWER_ADDR}` | 1921528 | 2026-12-17T09:42:00Z | 11 | 0 |
| 2 | issued | `{DESK_ADDR}` | 1921503 | 2026-12-17T09:40:31Z | 0 | 0 |
| 1 | registered | `{ADMIN_ADDR}` | 1921501 | 2026-12-17T09:40:25Z | 0 | 0 |
""",
    "MIC-04": f"""# StopTag asset `MIC-04`

- Status: **REPAIR_RECORDED**
- Revision: `4`
- Updated: `2026-12-17T09:42:53Z` at height `1921539`
- Fault code: `24`
- Repair revision: `4`
- Repair code: `31`
- Repair attested by: `{MAINT_ADDR}`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 4 | repair-recorded | `{MAINT_ADDR}` | 1921539 | 2026-12-17T09:42:53Z | 0 | 31 |
| 3 | fault-returned | `{BORROWER_ADDR}` | 1921528 | 2026-12-17T09:42:00Z | 24 | 0 |
| 2 | issued | `{DESK_ADDR}` | 1921503 | 2026-12-17T09:40:31Z | 0 | 0 |
| 1 | registered | `{ADMIN_ADDR}` | 1921501 | 2026-12-17T09:40:25Z | 0 | 0 |
""",
    "SCOPE-05": f"""# StopTag asset `SCOPE-05`

- Status: **AVAILABLE**
- Revision: `5`
- Updated: `2026-12-17T09:45:10Z` at height `1921560`
- Fault code: `19`
- Repair revision: `4`
- Repair code: `7`
- Repair attested by: `{MAINT_ADDR}`
- Cleared repair revision: `4`
- Clearance attested by: `{INSP_ADDR}`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 5 | repair-cleared | `{INSP_ADDR}` | 1921560 | 2026-12-17T09:45:10Z | 0 | 7 |
| 4 | repair-recorded | `{MAINT_ADDR}` | 1921555 | 2026-12-17T09:44:50Z | 0 | 7 |
| 3 | held | `{DESK_ADDR}` | 1921550 | 2026-12-17T09:44:30Z | 19 | 0 |
| 1 | registered | `{ADMIN_ADDR}` | 1921540 | 2026-12-17T09:44:00Z | 0 | 0 |
""",
}


def _svg_to_matrix(svg_text: str, quiet_zone: int = 4) -> list[list[bool]]:
    root = ET.fromstring(svg_text)
    view_box = root.attrib["viewBox"].split()
    total = int(view_box[2])
    n = total - 2 * quiet_zone
    matrix = [[False] * n for _ in range(n)]
    path_el = root.find("{http://www.w3.org/2000/svg}path")
    assert path_el is not None
    d = path_el.attrib["d"]
    for match in re.finditer(r"M(\d+),(\d+)h(\d+)v1h-(\d+)z", d):
        x, y, w, back_w = map(int, match.groups())
        if w != back_w:
            raise ValueError(f"Mismatched SVG rect backtrack width: {w} != {back_w}")
        r = y - quiet_zone
        for dx in range(w):
            matrix[r][x - quiet_zone + dx] = True
    return matrix


def _decode_qr_matrix(matrix: list[list[bool]]) -> str:
    """Independent QR verifier: checks finder/format/RS syndromes and decodes UTF-8."""
    size = len(matrix)
    version = (size - 17) // 4
    assert size == 17 + 4 * version

    # Read format info copy 1
    fmt1 = 0
    for i in range(6):
        fmt1 = (fmt1 << 1) | int(matrix[8][i])
    fmt1 = (fmt1 << 1) | int(matrix[8][7])
    fmt1 = (fmt1 << 1) | int(matrix[8][8])
    fmt1 = (fmt1 << 1) | int(matrix[7][8])
    for i in range(6):
        fmt1 = (fmt1 << 1) | int(matrix[5 - i][8])

    # Read format info copy 2
    fmt2 = 0
    for i in range(7):
        fmt2 = (fmt2 << 1) | int(matrix[size - 1 - i][8])
    for i in range(8):
        fmt2 = (fmt2 << 1) | int(matrix[8][size - 8 + i])

    assert fmt1 == fmt2
    unmasked_fmt = fmt1 ^ 0x5412
    ec_format_bits = (unmasked_fmt >> 13) & 0b11
    mask_id = (unmasked_fmt >> 10) & 0b111
    assert fmt1 == _bch_format(ec_format_bits, mask_id)

    # Dark module check
    assert matrix[4 * version + 9][8] is True

    # Version info check for V >= 7
    if version >= 7:
        ver_a = 0
        ver_b = 0
        for i in range(18):
            r = size - 11 + (i % 3)
            c = i // 3
            if matrix[r][c]:
                ver_a |= 1 << i
            if matrix[c][r]:
                ver_b |= 1 << i
        assert ver_a == ver_b == _bch_version(version)

    spec = next(
        s for s in _SPECS if s.version == version and s.ec_format_bits == ec_format_bits
    )
    _, is_function = _build_base_matrix(version)
    mask_fn = _MASK_FUNCS[mask_id]

    bits: list[int] = []
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_function[row][c]:
                    val = matrix[row][c]
                    if mask_fn(row, c):
                        val = not val
                    bits.append(1 if val else 0)
        upward = not upward
        col -= 2

    total_cw = spec.total_data_codewords + spec.ec_per_block * sum(
        n for n, _ in spec.groups
    )
    codewords = []
    for i in range(total_cw):
        cw = 0
        for b in bits[i * 8 : (i + 1) * 8]:
            cw = (cw << 1) | b
        codewords.append(cw)

    # De-interleave blocks
    block_lens = [d for n, d in spec.groups for _ in range(n)]
    data_blocks = [[] for _ in block_lens]
    idx = 0
    max_len = max(block_lens)
    for pos in range(max_len):
        for b_idx, blen in enumerate(block_lens):
            if pos < blen:
                data_blocks[b_idx].append(codewords[idx])
                idx += 1

    ec_blocks = [[] for _ in block_lens]
    for _ in range(spec.ec_per_block):
        for b_idx in range(len(block_lens)):
            ec_blocks[b_idx].append(codewords[idx])
            idx += 1

    # Verify RS syndromes == 0 for every block (eval codeword polynomial at alpha^0..alpha^(ec-1))
    for d_blk, ec_blk in zip(data_blocks, ec_blocks):
        full = d_blk + ec_blk
        for root_exp in range(spec.ec_per_block):
            root = _GF_EXP[root_exp]
            acc = 0
            for coef in full:
                acc = _gf_mul(acc, root) ^ coef
            assert acc == 0, f"Non-zero RS syndrome for root alpha^{root_exp}"

    data_bytes = [b for blk in data_blocks for b in blk]
    data_bits: list[int] = []
    for b in data_bytes:
        for shift in range(7, -1, -1):
            data_bits.append((b >> shift) & 1)

    def read_int(offset: int, width: int) -> int:
        val = 0
        for k in range(width):
            val = (val << 1) | data_bits[offset + k]
        return val

    mode = read_int(0, 4)
    assert mode == 0b0100  # Byte mode
    count_bits = 8 if version <= 9 else 16
    length = read_int(4, count_bits)
    pos = 4 + count_bits
    out = bytearray()
    for _ in range(length):
        out.append(read_int(pos, 8))
        pos += 8
    return out.decode("utf-8")


class ParserTests(unittest.TestCase):
    def test_asset_id_validation(self) -> None:
        self.assertTrue(is_valid_asset_id("av-tripod-01"))
        self.assertTrue(is_valid_asset_id("A1B"))
        self.assertTrue(is_valid_asset_id("A" * 24))
        self.assertFalse(is_valid_asset_id("AB"))
        self.assertFalse(is_valid_asset_id("A" * 25))
        self.assertFalse(is_valid_asset_id("-bad"))
        self.assertFalse(is_valid_asset_id("bad-"))
        self.assertFalse(is_valid_asset_id("bad_id"))
        self.assertFalse(is_valid_asset_id("bad/id"))
        self.assertFalse(is_valid_asset_id("av-tripod-01\n"))

    def test_parse_index_markdown(self) -> None:
        parsed = parse_index_markdown(SAMPLE_INDEX_MD)
        self.assertEqual(len(parsed["assets"]), 5)
        self.assertEqual(parsed["assets"][0]["id"], "AV-TRIPOD-01")
        self.assertEqual(parsed["assets"][2]["status"], "HELD")
        self.assertEqual(parsed["assets"][2]["revision"], 3)
        self.assertEqual(
            parsed["roles"],
            {
                "admin": ADMIN_ADDR,
                "desk": DESK_ADDR,
                "maintainer": MAINT_ADDR,
                "inspector": INSP_ADDR,
            },
        )

    def test_parse_asset_states_and_distinct_clearance(self) -> None:
        avail = parse_asset_markdown(SAMPLE_ASSETS_MD["AV-TRIPOD-01"])
        assert avail is not None
        self.assertEqual(avail["status"], "AVAILABLE")
        self.assertEqual(avail["revision"], 1)
        self.assertIsNone(avail["borrower"])
        self.assertIsNone(avail["distinct_clearance"])
        self.assertEqual(len(avail["history"]), 1)

        checked = parse_asset_markdown(SAMPLE_ASSETS_MD["SONY-FX3-02"])
        assert checked is not None
        self.assertEqual(checked["status"], "CHECKED_OUT")
        self.assertEqual(checked["borrower"], BORROWER_ADDR)

        held = parse_asset_markdown(SAMPLE_ASSETS_MD["DRILL-03"])
        assert held is not None
        self.assertEqual(held["status"], "HELD")
        self.assertEqual(held["fault_code"], 11)
        self.assertEqual(held["history"][0]["transition"], "fault-returned")

        rep = parse_asset_markdown(SAMPLE_ASSETS_MD["MIC-04"])
        assert rep is not None
        self.assertEqual(rep["status"], "REPAIR_RECORDED")
        self.assertEqual(rep["repair_revision"], 4)
        self.assertEqual(rep["repair_code"], 31)
        self.assertEqual(rep["repairer"], MAINT_ADDR)
        self.assertIsNone(rep["cleared_by"])
        self.assertIsNone(rep["distinct_clearance"])

    def test_parse_dji_mic_historical_repairer_recovery(self) -> None:
        dji_md = f"""# StopTag asset `dji-mic-04`

- Status: **AVAILABLE**
- Revision: `7`
- Updated: `2026-12-17T09:43:32Z` at height `1921550`
- Cleared repair revision: `4`
- Clearance attested by: `{INSP_ADDR}`

## Recent transitions

| Revision | Transition | Actor | Height | Timestamp | Fault | Repair |
|---:|---|---|---:|---|---:|---:|
| 7 | returned | `{BORROWER_ADDR}` | 1921550 | 2026-12-17T09:43:32Z | 0 | 0 |
| 6 | issued | `{DESK_ADDR}` | 1921549 | 2026-12-17T09:43:27Z | 0 | 0 |
| 5 | repair-cleared | `{INSP_ADDR}` | 1921547 | 2026-12-17T09:43:20Z | 0 | 35 |
| 4 | repair-recorded | `{MAINT_ADDR}` | 1921546 | 2026-12-17T09:43:16Z | 0 | 35 |
| 3 | fault-returned | `{BORROWER_ADDR}` | 1921545 | 2026-12-17T09:43:13Z | 15 | 0 |
| 2 | issued | `{DESK_ADDR}` | 1921543 | 2026-12-17T09:43:06Z | 0 | 0 |
| 1 | registered | `{ADMIN_ADDR}` | 1921542 | 2026-12-17T09:43:03Z | 0 | 0 |
"""
        parsed = parse_asset_markdown(dji_md, asset_id="dji-mic-04")
        assert parsed is not None
        self.assertEqual(parsed["status"], "AVAILABLE")
        self.assertEqual(parsed["repairer"], MAINT_ADDR)
        self.assertEqual(parsed["repair_code"], 35)
        self.assertEqual(parsed["repair_revision"], 4)
        self.assertEqual(parsed["cleared_revision"], 4)
        self.assertEqual(parsed["cleared_by"], INSP_ADDR)
        self.assertTrue(parsed["distinct_clearance"])

        same_signer_md = dji_md.replace(f"| 4 | repair-recorded | `{MAINT_ADDR}` |", f"| 4 | repair-recorded | `{INSP_ADDR}` |")
        same_parsed = parse_asset_markdown(same_signer_md, asset_id="dji-mic-04")
        assert same_parsed is not None
        self.assertFalse(same_parsed["distinct_clearance"])

        cleared = parse_asset_markdown(SAMPLE_ASSETS_MD["SCOPE-05"])
        assert cleared is not None
        self.assertEqual(cleared["status"], "AVAILABLE")
        self.assertEqual(cleared["cleared_revision"], 4)
        self.assertEqual(cleared["cleared_by"], INSP_ADDR)
        self.assertTrue(cleared["distinct_clearance"])
        self.assertEqual(cleared["history"][0]["revision"], 5)
        self.assertEqual(cleared["history"][-1]["revision"], 1)

        same_signer_md = SAMPLE_ASSETS_MD["SCOPE-05"].replace(INSP_ADDR, MAINT_ADDR)
        same_signer = parse_asset_markdown(same_signer_md)
        assert same_signer is not None
        self.assertFalse(same_signer["distinct_clearance"])

    def test_parse_missing_asset(self) -> None:
        self.assertIsNone(
            parse_asset_markdown("# StopTag asset not found\n\nNo registered asset exists.\n")
        )
        self.assertIsNone(
            parse_asset_markdown("# Unknown page\n\n- Status: **AVAILABLE**\n- Revision: `1`\n", asset_id="DRILL-03")
        )
        self.assertIsNone(
            parse_asset_markdown(SAMPLE_ASSETS_MD["DRILL-03"], asset_id="OTHER-99")
        )


class QrTests(unittest.TestCase):
    def test_qr_svg_roundtrip_decode_multiple_versions(self) -> None:
        urls = [
            f"https://onyx.testnets.gno.land/r/{ADMIN_ADDR}/stoptagapp:asset/AV-TRIPOD-01",
            f"https://onyx.testnets.gno.land/r/{ADMIN_ADDR}/stoptagapp:asset/MAX-LEN-ASSET-ID-24-CHAR",
            "https://stoptag.sieralabs.com/?asset=DRILL-03",
            "https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/EXTRA-LONG-VERSION-7-PLUS-CHECK-0123456789ABCDEF",
            "https://onyx.testnets.gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp:asset/V10-L-CAPACITY-CHECK-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
        ]
        for url in urls:
            svg = render_qr_svg(url)
            self.assertIn("<svg", svg)
            self.assertIn('shape-rendering="crispEdges"', svg)
            matrix = _svg_to_matrix(svg)
            self.assertEqual(matrix, encode_qr_matrix(url))
            decoded = _decode_qr_matrix(matrix)
            self.assertEqual(decoded, url)

    def test_qr_svg_lru_cache(self) -> None:
        render_qr_svg.cache_clear()
        url = f"https://onyx.testnets.gno.land/r/{ADMIN_ADDR}/stoptagapp:asset/dji-mic-04"
        first = render_qr_svg(url)
        second = render_qr_svg(url)
        self.assertEqual(first, second)
        info = render_qr_svg.cache_info()
        self.assertGreaterEqual(info.hits, 1)


class _MockRpcState:
    def __init__(self) -> None:
        self.fail = False
        self.status_calls = 0
        self.qrender_calls = 0


def _make_mock_rpc_handler(state: _MockRpcState):
    class MockRpcHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            if state.fail:
                self.send_response(HTTPStatus.BAD_GATEWAY)
                self.end_headers()
                return

            parsed = urlparse(self.path)
            if parsed.path == "/status":
                state.status_calls += 1
                body = json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": "",
                        "result": {
                            "node_info": {"network": "onyx-1"},
                            "sync_info": {
                                "latest_block_height": "1921560",
                                "latest_block_time": "2026-12-17T09:45:10Z",
                            },
                        },
                    }
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path == "/abci_query":
                state.qrender_calls += 1
                qs = parse_qs(parsed.query)
                raw_hex = (qs.get("data") or [""])[0]
                if raw_hex.startswith("0x"):
                    try:
                        query_str = bytes.fromhex(raw_hex[2:]).decode("utf-8")
                    except (ValueError, UnicodeDecodeError):
                        self.send_response(HTTPStatus.BAD_REQUEST)
                        self.end_headers()
                        return
                else:
                    query_str = unquote(raw_hex).strip('"')

                if query_str == f"{PKG_PATH}:":
                    md = SAMPLE_INDEX_MD
                elif query_str.startswith(f"{PKG_PATH}:asset/"):
                    aid = query_str.split(":asset/", 1)[1]
                    md = SAMPLE_ASSETS_MD.get(
                        aid,
                        "# StopTag asset not found\n\nNo registered asset exists at this status path.\n",
                    )
                else:
                    md = "# StopTag\n\nUnknown status path.\n"

                b64 = base64.b64encode(md.encode("utf-8")).decode("ascii")
                body = json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": "",
                        "result": {"response": {"ResponseBase": {"Data": b64}}},
                    }
                ).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            self.send_response(HTTPStatus.NOT_FOUND)
            self.end_headers()

    return MockRpcHandler


class ServerIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rpc_state = _MockRpcState()
        self.rpc_server = ThreadingHTTPServer(
            ("127.0.0.1", 0), _make_mock_rpc_handler(self.rpc_state)
        )
        self.rpc_thread = threading.Thread(
            target=self.rpc_server.serve_forever, daemon=True
        )
        self.rpc_thread.start()
        rpc_port = self.rpc_server.server_address[1]

        self.cfg = Config(
            host="127.0.0.1",
            port=0,
            rpc_url=f"http://127.0.0.1:{rpc_port}/abci_query",
            pkg_path=PKG_PATH,
            cache_ttl=15.0,
            rpc_timeout=2.0,
        )
        self.web_server = create_server(self.cfg)
        self.web_thread = threading.Thread(
            target=self.web_server.serve_forever, daemon=True
        )
        self.web_thread.start()
        self.base = f"http://127.0.0.1:{self.web_server.server_address[1]}"

    def tearDown(self) -> None:
        self.web_server.service.stop_background_refresh()
        self.web_server.shutdown()
        self.web_server.server_close()
        self.rpc_server.shutdown()
        self.rpc_server.server_close()

    def _get(self, path: str) -> tuple[int, dict[str, str], bytes]:
        req = Request(f"{self.base}{path}")
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except HTTPError as err:
            return err.code, dict(err.headers.items()), err.read()

    def test_static_and_traversal_protection(self) -> None:
        status, headers, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn(b"STOPTAG", body)
        for marker in (
            b"/app.css?v=5",
            b"/app.js?v=3",
            b'id="printableQrTag"',
            b'id="heroPrinterTag"',
            b'id="downloadPngBtn"',
            b'id="live-tag"',
            b'id="fleet"',
            b'id="guard"',
            b'id="roles"',
        ):
            self.assertIn(marker, body)

        status_css, headers_css, _ = self._get("/app.css?v=5")
        self.assertEqual(status_css, 200)
        self.assertIn("text/css", headers_css.get("Content-Type", ""))

        status_js, headers_js, js_body = self._get("/app.js?v=3")
        self.assertEqual(status_js, 200)
        self.assertIn("javascript", headers_js.get("Content-Type", ""))
        self.assertNotIn(b"innerHTML", js_body)

        for bad_path in ("/../server.py", "/%2e%2e/server.py", "/../../etc/passwd"):
            st, _, _ = self._get(bad_path)
            self.assertIn(st, (403, 404))

    def test_health_desk_asset_and_qr_endpoints(self) -> None:
        st, _, raw = self._get("/api/health")
        self.assertEqual(st, 200)
        health = json.loads(raw)
        self.assertTrue(health["ok"])
        self.assertEqual(health["network"], "onyx-1")
        self.assertEqual(health["height"], 1921560)
        self.assertEqual(health["assets_count"], 5)
        self.assertEqual(
            health["status_counts"],
            {"available": 2, "checked_out": 1, "held": 1, "repair_recorded": 1},
        )
        initial_calls = self.rpc_state.status_calls

        # Second call within 15s TTL must hit cache
        st2, _, raw2 = self._get("/api/desk")
        self.assertEqual(st2, 200)
        self.assertEqual(self.rpc_state.status_calls, initial_calls)
        desk = json.loads(raw2)
        self.assertEqual(desk["summary"]["total"], 5)
        self.assertEqual(desk["roles"]["inspector"], INSP_ADDR)

        st_asset, _, raw_asset = self._get("/api/asset/SCOPE-05")
        self.assertEqual(st_asset, 200)
        scope = json.loads(raw_asset)
        self.assertTrue(scope["distinct_clearance"])
        self.assertEqual(scope["repairer"], MAINT_ADDR)
        self.assertEqual(scope["cleared_by"], INSP_ADDR)

        for invalid in ("ab", "-bad", "bad-", "bad_id", "too-long-asset-identifier-25"):
            st_bad, _, _ = self._get(f"/api/asset/{invalid}")
            self.assertEqual(st_bad, 400)

        st_missing, _, _ = self._get("/api/asset/UNKNOWN-99")
        self.assertEqual(st_missing, 404)

        st_qr, hdr_qr, svg_bytes = self._get("/api/qr?id=DRILL-03")
        self.assertEqual(st_qr, 200)
        self.assertEqual(hdr_qr.get("Content-Type"), "image/svg+xml")
        self.assertEqual(hdr_qr.get("Cache-Control"), "public, max-age=3600")
        decoded = _decode_qr_matrix(_svg_to_matrix(svg_bytes.decode("utf-8")))
        self.assertEqual(
            decoded,
            f"https://onyx.testnets.gno.land/r/{ADMIN_ADDR}/stoptagapp:asset/DRILL-03",
        )

        st_bad_qr, _, _ = self._get("/api/qr?id=-invalid")
        self.assertEqual(st_bad_qr, 400)

    def test_rpc_failure_fallback_warm_and_cold(self) -> None:
        # Warm cache first
        st, _, _ = self._get("/api/desk")
        self.assertEqual(st, 200)

        # Force cache expiry + RPC failure -> serves stale snapshot immediately (non-blocking SWR)
        self.rpc_state.fail = True
        with self.web_server.service._lock:
            self.web_server.service._cached_at_mono = time.monotonic() - 100.0
        st_stale, _, raw_stale = self._get("/api/desk")
        self.assertEqual(st_stale, 200)
        stale_data = json.loads(raw_stale)
        self.assertTrue(stale_data["stale"])

        # Async background refresh settles with rpc_error shortly after
        deadline = time.monotonic() + 2.0
        while "rpc_error" not in stale_data and time.monotonic() < deadline:
            time.sleep(0.02)
            st_stale, _, raw_stale = self._get("/api/desk")
            self.assertEqual(st_stale, 200)
            stale_data = json.loads(raw_stale)
        self.assertIn("rpc_error", stale_data)

        # Cold cache + RPC failure -> clean 503
        cold_service = DeskService(self.cfg)
        with self.assertRaises(RpcUnavailableError):
            cold_service.get_desk()
        with self.web_server.service._lock:
            self.web_server.service._snapshot = None
        st_cold, _, raw_cold = self._get("/api/health")
        self.assertEqual(st_cold, 503)
        self.assertFalse(json.loads(raw_cold)["ok"])


    def test_rpc_malformed_shapes_and_bom(self) -> None:
        from web.server import OnyxRpcClient, RpcUnavailableError

        client = OnyxRpcClient("not-a-url")
        with self.assertRaises(RpcUnavailableError):
            client.fetch_status()

        # Test UTF-8 BOM + non-dict result handling via custom mock handler
        class EdgeRpcHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                if parsed.path == "/status":
                    body = ("\ufeff" + json.dumps({
                        "jsonrpc": "2.0",
                        "result": {
                            "node_info": {"network": "onyx-1"},
                            "sync_info": {"latest_block_height": "99", "latest_block_time": "2026-12-17T00:00:00Z"},
                        },
                    })).encode("utf-8")
                else:
                    body = json.dumps({
                        "jsonrpc": "2.0",
                        "result": {"response": {"ResponseBase": {"Data": None}}},
                    }).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        edge_srv = ThreadingHTTPServer(("127.0.0.1", 0), EdgeRpcHandler)
        edge_t = threading.Thread(target=edge_srv.serve_forever, daemon=True)
        edge_t.start()
        try:
            edge_client = OnyxRpcClient(f"http://127.0.0.1:{edge_srv.server_address[1]}")
            st = edge_client.fetch_status()
            self.assertEqual(st["height"], 99)
            with self.assertRaises(RpcUnavailableError):
                edge_client.query_render(f"{PKG_PATH}:")
        finally:
            edge_srv.shutdown()
            edge_srv.server_close()


    def test_ssr_bootstrap_injection_and_escaping(self) -> None:
        # Warm cache
        st, _, _ = self._get("/api/desk")
        self.assertEqual(st, 200)

        # Inject XSS-dangerous characters into cached snapshot copy
        with self.web_server.service._lock:
            snap = dict(self.web_server.service._snapshot)
            snap["pkg_path"] = "</script><script>alert(1)</script>&\u2028"
            self.web_server.service._snapshot = snap

        st_root, _, body_bytes = self._get("/")
        self.assertEqual(st_root, 200)
        html = body_bytes.decode("utf-8")
        m = re.search(
            r'<script id="stoptag-bootstrap" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(m)
        assert m is not None
        raw_embedded = m.group(1)
        self.assertNotIn("</script>", raw_embedded)
        self.assertIn("\\u003c/script\\u003e", raw_embedded)
        self.assertIn("\\u0026", raw_embedded)
        decoded = json.loads(raw_embedded)
        self.assertEqual(decoded["pkg_path"], "</script><script>alert(1)</script>&\u2028")

        safe_str = _serialize_bootstrap_json({"x": "<>&\u2028\u2029"})
        self.assertNotIn("<", safe_str)
        self.assertNotIn(">", safe_str)
        self.assertNotIn("&", safe_str)

    def test_background_prewarm_and_nonblocking_swr(self) -> None:
        class SlowRpcClient:
            def __init__(self) -> None:
                self.calls = 0

            def fetch_status(self) -> dict[str, object]:
                self.calls += 1
                if self.calls > 1:
                    time.sleep(0.35)
                return {
                    "network": "onyx-1",
                    "height": 1922000 + self.calls,
                    "block_time": "2026-12-17T10:00:00Z",
                }

            def query_render(self, render_path: str) -> str:
                if render_path.endswith(":"):
                    return SAMPLE_INDEX_MD
                aid = render_path.split(":asset/", 1)[1]
                return SAMPLE_ASSETS_MD[aid]

        slow_cfg = Config(host="127.0.0.1", port=0, pkg_path=PKG_PATH, cache_ttl=10.0, rpc_timeout=2.0)
        svc = DeskService(slow_cfg, client=SlowRpcClient())  # type: ignore[arg-type]
        svc.start_background_refresh()
        try:
            deadline = time.monotonic() + 2.0
            while svc.peek_desk() is None and time.monotonic() < deadline:
                time.sleep(0.01)
            warm = svc.peek_desk()
            self.assertIsNotNone(warm)

            # Force expiry; subsequent get_desk/get_health MUST return from RAM in <50ms despite 350ms RPC
            with svc._lock:
                svc._cached_at_mono = time.monotonic() - 100.0
            t0 = time.monotonic()
            desk = svc.get_desk()
            health = svc.get_health()
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 0.05)
            self.assertTrue(desk["stale"])
            self.assertTrue(health["ok"])
        finally:
            svc.stop_background_refresh()
            self.assertIsNone(svc._bg_thread)

    def test_zero_ttl_disables_cache_and_background_loop(self) -> None:
        class CountingRpcClient:
            def __init__(self) -> None:
                self.calls = 0

            def fetch_status(self) -> dict[str, object]:
                self.calls += 1
                return {
                    "network": "onyx-1",
                    "height": 1923000 + self.calls,
                    "block_time": "2026-12-17T10:00:00Z",
                }

            def query_render(self, render_path: str) -> str:
                if render_path.endswith(":"):
                    return SAMPLE_INDEX_MD
                aid = render_path.split(":asset/", 1)[1]
                return SAMPLE_ASSETS_MD[aid]

        client = CountingRpcClient()
        zero_cfg = Config(host="127.0.0.1", port=0, pkg_path=PKG_PATH, cache_ttl=0.0, rpc_timeout=2.0)
        svc = DeskService(zero_cfg, client=client)  # type: ignore[arg-type]
        svc.start_background_refresh()
        self.assertIsNone(svc._bg_thread)
        self.assertEqual(client.calls, 0)
        self.assertIsNone(svc.peek_desk())

        d1 = svc.get_desk()
        d2 = svc.get_desk()
        self.assertEqual(d1["height"], 1923001)
        self.assertEqual(d2["height"], 1923002)
        self.assertEqual(client.calls, 2)


if __name__ == "__main__":
    unittest.main()
