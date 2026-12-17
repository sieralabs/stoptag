"""Read-only HTTP server for the StopTag Live QR Desk companion app (stdlib only)."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import mimetypes
import os
from pathlib import Path
import threading
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, unquote, urlparse, urlsplit
from urllib.request import Request, urlopen

from web.parser import is_valid_asset_id, parse_asset_markdown, parse_index_markdown
from web.qr import render_qr_svg


DEFAULT_RPC_URL = "https://rpc.onyx.testnets.gno.land"
DEFAULT_PKG_PATH = "gno.land/r/g1eu99wwrf3ahhg9r36pf3rdcfj22x9pjrzuezpq/stoptagapp"
DEFAULT_GNOWEB_BASE = "https://onyx.testnets.gno.land"
STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_RPC_BODY_BYTES = 2 * 1024 * 1024
MAX_INDEX_ASSETS = 64
STALE_RETRY_BACKOFF_SECONDS = 5.0

_MIME_OVERRIDES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


class RpcUnavailableError(RuntimeError):
    """Raised when the Onyx RPC cannot be reached and no cached snapshot exists."""


@dataclass(frozen=True)
class Config:
    host: str = "0.0.0.0"
    port: int = 3018
    rpc_url: str = DEFAULT_RPC_URL
    pkg_path: str = DEFAULT_PKG_PATH
    gnoweb_base: str = DEFAULT_GNOWEB_BASE
    cache_ttl: float = 15.0
    rpc_timeout: float = 8.0

    @classmethod
    def from_env(cls) -> Config:
        raw_port_str = os.environ.get("STOPTAG_WEB_PORT", "3018")
        try:
            raw_port = int(raw_port_str)
        except ValueError as exc:
            raise ValueError(f"Invalid STOPTAG_WEB_PORT: {raw_port_str!r}") from exc
        if not (0 <= raw_port <= 65535):
            raise ValueError(f"STOPTAG_WEB_PORT out of range: {raw_port}")

        raw_ttl_str = os.environ.get("STOPTAG_CACHE_TTL", "15")
        try:
            cache_ttl = float(raw_ttl_str)
        except ValueError as exc:
            raise ValueError(f"Invalid STOPTAG_CACHE_TTL: {raw_ttl_str!r}") from exc
        if not math.isfinite(cache_ttl) or cache_ttl < 0:
            raise ValueError(f"Invalid STOPTAG_CACHE_TTL: {cache_ttl}")

        raw_timeout_str = os.environ.get("STOPTAG_RPC_TIMEOUT", "8")
        try:
            rpc_timeout = float(raw_timeout_str)
        except ValueError as exc:
            raise ValueError(f"Invalid STOPTAG_RPC_TIMEOUT: {raw_timeout_str!r}") from exc
        if not math.isfinite(rpc_timeout) or rpc_timeout <= 0 or rpc_timeout > 120:
            raise ValueError(f"Invalid STOPTAG_RPC_TIMEOUT: {rpc_timeout}")
        return cls(
            host=os.environ.get("STOPTAG_WEB_HOST", "0.0.0.0"),
            port=raw_port,
            rpc_url=os.environ.get("STOPTAG_RPC_URL", DEFAULT_RPC_URL),
            pkg_path=os.environ.get("STOPTAG_PKG_PATH", DEFAULT_PKG_PATH),
            gnoweb_base=os.environ.get("STOPTAG_GNOWEB_BASE", DEFAULT_GNOWEB_BASE),
            cache_ttl=cache_ttl,
            rpc_timeout=rpc_timeout,
        )


def normalize_rpc_base(rpc_url: str) -> str:
    base = rpc_url.strip().rstrip("/")
    for suffix in ("/abci_query", "/status"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    return base.rstrip("/")


def build_gnoweb_url(gnoweb_base: str, pkg_path: str, suffix: str = "") -> str:
    rel = pkg_path[len("gno.land/") :] if pkg_path.startswith("gno.land/") else pkg_path.lstrip("/")
    return f"{gnoweb_base.rstrip('/')}/{rel}{suffix}"


def _require_dict(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise RpcUnavailableError(f"Unexpected RPC {label} shape")
    return value


def _serialize_bootstrap_json(payload: dict[str, Any]) -> str:
    """Serialize JSON safely for inline <script type="application/json"> embedding."""
    raw = json.dumps(payload, separators=(",", ":"))
    return (
        raw.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


class OnyxRpcClient:
    """Minimal read-only client for Gno Tendermint/BFT JSON-RPC endpoints."""

    def __init__(self, rpc_url: str, timeout: float = 8.0) -> None:
        self.base_url = normalize_rpc_base(rpc_url)
        self.timeout = timeout

    def _get_json(self, url: str) -> dict[str, Any]:
        try:
            parsed = urlparse(url)
        except ValueError as exc:
            raise RpcUnavailableError("Invalid RPC URL") from exc
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise RpcUnavailableError("Invalid RPC URL")
        try:
            req = Request(
                url,
                headers={"Accept": "application/json", "User-Agent": "stoptag-web/1.0"},
            )
            with urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read(MAX_RPC_BODY_BYTES + 1)
        except (HTTPError, URLError, HTTPException, OSError, TimeoutError, ValueError) as exc:
            raise RpcUnavailableError(f"RPC request failed: {exc}") from exc

        if len(raw) > MAX_RPC_BODY_BYTES:
            raise RpcUnavailableError("RPC response exceeded size limit")
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
            raise RpcUnavailableError(f"Invalid RPC JSON response: {exc}") from exc
        if not isinstance(data, dict):
            raise RpcUnavailableError("Unexpected RPC payload shape")
        if "error" in data and data["error"]:
            raise RpcUnavailableError(f"RPC returned error: {data['error']}")
        return data

    def fetch_status(self) -> dict[str, Any]:
        payload = self._get_json(f"{self.base_url}/status")
        result = _require_dict(payload.get("result"), "status.result")
        node_info = _require_dict(result.get("node_info") or {}, "status.node_info")
        sync_info = _require_dict(result.get("sync_info") or {}, "status.sync_info")
        raw_height = sync_info.get("latest_block_height")
        if isinstance(raw_height, bool) or raw_height is None:
            raise RpcUnavailableError(f"Invalid block height: {raw_height!r}")
        try:
            height = int(raw_height)
        except (TypeError, ValueError, OverflowError) as exc:
            raise RpcUnavailableError(f"Invalid block height: {raw_height!r}") from exc
        if height < 0:
            raise RpcUnavailableError(f"Negative block height: {height}")
        return {
            "network": str(node_info.get("network") or "unknown"),
            "height": height,
            "block_time": str(sync_info.get("latest_block_time") or ""),
        }

    def query_render(self, render_path: str) -> str:
        hex_data = "0x" + render_path.encode("utf-8").hex()
        q_path = quote('"vm/qrender"', safe="")
        url = f"{self.base_url}/abci_query?path={q_path}&data={hex_data}"
        payload = self._get_json(url)
        result = _require_dict(payload.get("result"), "abci_query.result")
        response = _require_dict(result.get("response"), "abci_query.response")
        resp_base = _require_dict(response.get("ResponseBase"), "abci_query.ResponseBase")
        err = resp_base.get("Error")
        if err:
            raise RpcUnavailableError(f"ABCI query error: {err}")
        b64_data = resp_base.get("Data")
        if not isinstance(b64_data, str) or not b64_data:
            raise RpcUnavailableError("Missing ABCI render data")
        try:
            return base64.b64decode(b64_data, validate=True).decode("utf-8-sig")
        except (ValueError, UnicodeDecodeError) as exc:
            raise RpcUnavailableError(f"Invalid base64 render data: {exc}") from exc


class DeskService:
    """Thread-safe 15s TTL-cached aggregator for live StopTag desk & asset views."""

    def __init__(self, config: Config, client: OnyxRpcClient | None = None) -> None:
        self.config = config
        self.client = client or OnyxRpcClient(config.rpc_url, timeout=config.rpc_timeout)
        self._lock = threading.Lock()
        self._refresh_lock = threading.Lock()
        self._snapshot: dict[str, Any] | None = None
        self._cached_at_mono: float = 0.0
        self._last_error: str | None = None
        self._last_error_mono: float = 0.0
        self._bg_stop = threading.Event()
        self._bg_thread: threading.Thread | None = None
        self._refresh_in_flight = False

    def _fetch_asset_detail(self, asset_id: str) -> dict[str, Any] | None:
        asset_md = self.client.query_render(f"{self.config.pkg_path}:asset/{asset_id}")
        detail = parse_asset_markdown(asset_md, asset_id=asset_id)
        if detail is None:
            return None
        detail["gnoweb_url"] = build_gnoweb_url(
            self.config.gnoweb_base,
            self.config.pkg_path,
            f":asset/{asset_id}",
        )
        return detail

    def _fetch_live_snapshot(self) -> dict[str, Any]:
        status = self.client.fetch_status()
        index_md = self.client.query_render(f"{self.config.pkg_path}:")
        parsed_index = parse_index_markdown(index_md)

        asset_ids = list(dict.fromkeys(
            entry["id"]
            for entry in parsed_index["assets"]
            if is_valid_asset_id(entry["id"])
        ))[:MAX_INDEX_ASSETS]

        assets: list[dict[str, Any]] = []
        if asset_ids:
            workers = min(4, len(asset_ids))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                for detail in pool.map(self._fetch_asset_detail, asset_ids):
                    if detail is not None:
                        assets.append(detail)

        summary = {
            "total": len(assets),
            "available": sum(1 for a in assets if a["status"] == "AVAILABLE"),
            "checked_out": sum(1 for a in assets if a["status"] == "CHECKED_OUT"),
            "held": sum(1 for a in assets if a["status"] == "HELD"),
            "repair_recorded": sum(1 for a in assets if a["status"] == "REPAIR_RECORDED"),
        }

        return {
            "network": status["network"],
            "height": status["height"],
            "block_time": status["block_time"],
            "pkg_path": self.config.pkg_path,
            "gnoweb_url": build_gnoweb_url(self.config.gnoweb_base, self.config.pkg_path),
            "roles": parsed_index["roles"],
            "summary": summary,
            "assets": assets,
            "cached_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def _do_refresh(self) -> dict[str, Any]:
        with self._refresh_lock:
            try:
                fresh = self._fetch_live_snapshot()
            except RpcUnavailableError as exc:
                with self._lock:
                    self._last_error = str(exc)
                    self._last_error_mono = time.monotonic()
                raise
            with self._lock:
                self._snapshot = fresh
                self._cached_at_mono = time.monotonic()
                self._last_error = None
                self._last_error_mono = 0.0
                return fresh

    def _trigger_async_refresh(self) -> None:
        with self._lock:
            if self._refresh_in_flight:
                return
            self._refresh_in_flight = True

        def _runner() -> None:
            try:
                self._do_refresh()
            except RpcUnavailableError:
                pass
            except Exception:
                pass
            finally:
                with self._lock:
                    self._refresh_in_flight = False

        try:
            threading.Thread(
                target=_runner,
                name="stoptag-async-refresh",
                daemon=True,
            ).start()
        except BaseException:
            with self._lock:
                self._refresh_in_flight = False
            raise

    def _background_loop(self) -> None:
        while not self._bg_stop.is_set():
            with self._lock:
                already_inflight = self._refresh_in_flight
                if not already_inflight:
                    self._refresh_in_flight = True
            if not already_inflight:
                try:
                    self._do_refresh()
                except RpcUnavailableError:
                    pass
                except Exception:
                    pass
                finally:
                    with self._lock:
                        self._refresh_in_flight = False
            interval = max(0.05, float(self.config.cache_ttl))
            self._bg_stop.wait(interval)

    def start_background_refresh(self) -> None:
        """Start daemon thread that pre-warms immediately and refreshes every TTL."""
        if self.config.cache_ttl <= 0:
            return
        with self._lock:
            if self._bg_thread is not None and self._bg_thread.is_alive():
                return
            self._bg_stop.clear()
            self._bg_thread = threading.Thread(
                target=self._background_loop,
                name="stoptag-bg-refresh",
                daemon=True,
            )
            self._bg_thread.start()

    def stop_background_refresh(self, timeout: float = 2.0) -> None:
        """Signal the background refresh loop to stop and join briefly."""
        self._bg_stop.set()
        with self._lock:
            thread = self._bg_thread
            self._bg_thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)

    def peek_desk(self) -> dict[str, Any] | None:
        """Return cached desk snapshot immediately from RAM without blocking on RPC."""
        if self.config.cache_ttl <= 0:
            return None
        now = time.monotonic()
        with self._lock:
            if self._snapshot is None:
                return None
            is_stale = (now - self._cached_at_mono) >= self.config.cache_ttl
            payload: dict[str, Any] = {**self._snapshot, "stale": is_stale}
            if is_stale and self._last_error is not None:
                payload["rpc_error"] = self._last_error
            return payload

    def get_desk(self) -> dict[str, Any]:
        if self.config.cache_ttl <= 0:
            try:
                fresh = self._do_refresh()
                return {**fresh, "stale": False}
            except RpcUnavailableError as exc:
                with self._lock:
                    if self._snapshot is not None:
                        return {**self._snapshot, "stale": True, "rpc_error": str(exc)}
                raise
        now = time.monotonic()
        with self._lock:
            if self._snapshot is not None:
                if (now - self._cached_at_mono) < self.config.cache_ttl:
                    return {**self._snapshot, "stale": False}
                backoff = min(STALE_RETRY_BACKOFF_SECONDS, self.config.cache_ttl)
                in_backoff = (
                    self._last_error is not None
                    and backoff > 0
                    and (now - self._last_error_mono) < backoff
                )
                payload: dict[str, Any] = {**self._snapshot, "stale": True}
                if self._last_error is not None:
                    payload["rpc_error"] = self._last_error
                should_refresh = not in_backoff
            else:
                backoff = min(STALE_RETRY_BACKOFF_SECONDS, self.config.cache_ttl)
                if (
                    self._last_error is not None
                    and backoff > 0
                    and (now - self._last_error_mono) < backoff
                ):
                    raise RpcUnavailableError(self._last_error)
                payload = {}
                should_refresh = True

        if payload:
            if should_refresh:
                self._trigger_async_refresh()
            return payload

        with self._refresh_lock:
            now = time.monotonic()
            with self._lock:
                if self._snapshot is not None:
                    if (now - self._cached_at_mono) < self.config.cache_ttl:
                        return {**self._snapshot, "stale": False}
                    res: dict[str, Any] = {**self._snapshot, "stale": True}
                    if self._last_error is not None:
                        res["rpc_error"] = self._last_error
                    return res
                backoff = min(STALE_RETRY_BACKOFF_SECONDS, self.config.cache_ttl)
                if (
                    self._last_error is not None
                    and backoff > 0
                    and (now - self._last_error_mono) < backoff
                ):
                    raise RpcUnavailableError(self._last_error)

            try:
                fresh = self._fetch_live_snapshot()
            except RpcUnavailableError as exc:
                with self._lock:
                    self._last_error = str(exc)
                    self._last_error_mono = time.monotonic()
                    if self._snapshot is not None:
                        res = {
                            **self._snapshot,
                            "stale": True,
                            "rpc_error": str(exc),
                        }
                        return res
                raise

            with self._lock:
                self._snapshot = fresh
                self._cached_at_mono = time.monotonic()
                self._last_error = None
                self._last_error_mono = 0.0
                return {**fresh, "stale": False}

    def get_health(self) -> dict[str, Any]:
        desk = self.get_desk()
        summary = desk["summary"]
        health: dict[str, Any] = {
            "ok": True,
            "network": desk["network"],
            "height": desk["height"],
            "block_time": desk["block_time"],
            "pkg_path": desk["pkg_path"],
            "assets_count": summary["total"],
            "status_counts": {
                "available": summary["available"],
                "checked_out": summary["checked_out"],
                "held": summary["held"],
                "repair_recorded": summary["repair_recorded"],
            },
            "stale": desk.get("stale", False),
        }
        if "rpc_error" in desk:
            health["rpc_error"] = desk["rpc_error"]
        return health

    def get_asset(self, asset_id: str) -> dict[str, Any] | None:
        desk = self.get_desk()
        for asset in desk["assets"]:
            if asset["id"] == asset_id:
                return {
                    **asset,
                    "network": desk["network"],
                    "height": desk["height"],
                    "block_time": desk["block_time"],
                    "pkg_path": desk["pkg_path"],
                    "roles": desk["roles"],
                    "stale": desk.get("stale", False),
                }
        return None


class StopTagHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64

    def __init__(
        self,
        server_address: tuple[str, int],
        service: DeskService,
        static_dir: Path = STATIC_DIR,
    ) -> None:
        self.service = service
        self.static_dir = static_dir.resolve()
        self._conn_sem = threading.BoundedSemaphore(64)
        super().__init__(server_address, StopTagRequestHandler)

    def process_request_thread(self, request: Any, client_address: Any) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._conn_sem.release()

    def process_request(self, request: Any, client_address: Any) -> None:
        if not self._conn_sem.acquire(timeout=1.0):
            self.close_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._conn_sem.release()
            raise

    def server_close(self) -> None:
        self.service.stop_background_refresh()
        super().server_close()


class StopTagRequestHandler(BaseHTTPRequestHandler):
    server: StopTagHTTPServer
    timeout = 10

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        cache_control: str = "no-cache",
        send_body: bool = True,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache_control)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if send_body and body:
            self.wfile.write(body)

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        send_body: bool = True,
    ) -> None:
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self._send_bytes(
            status,
            raw,
            "application/json; charset=utf-8",
            cache_control="no-store",
            send_body=send_body,
        )

    def do_HEAD(self) -> None:
        self._handle_request(send_body=False)

    def do_GET(self) -> None:
        self._handle_request(send_body=True)

    def _handle_request(self, send_body: bool) -> None:
        try:
            parsed = urlsplit(self.path)
        except ValueError:
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": "invalid request target"},
                send_body=send_body,
            )
            return
        raw_path = parsed.path

        if raw_path == "/api/health":
            try:
                payload = self.server.service.get_health()
                self._send_json(HTTPStatus.OK, payload, send_body=send_body)
            except RpcUnavailableError as exc:
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"ok": False, "error": str(exc)},
                    send_body=send_body,
                )
            return

        if raw_path == "/api/desk":
            try:
                payload = self.server.service.get_desk()
                self._send_json(HTTPStatus.OK, payload, send_body=send_body)
            except RpcUnavailableError as exc:
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"ok": False, "error": str(exc)},
                    send_body=send_body,
                )
            return

        if raw_path.startswith("/api/asset/"):
            asset_id = unquote(raw_path[len("/api/asset/") :])
            if not is_valid_asset_id(asset_id):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "invalid asset id"},
                    send_body=send_body,
                )
                return
            try:
                asset = self.server.service.get_asset(asset_id)
            except RpcUnavailableError as exc:
                self._send_json(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"ok": False, "error": str(exc)},
                    send_body=send_body,
                )
                return
            if asset is None:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"error": "asset not found", "id": asset_id},
                    send_body=send_body,
                )
                return
            self._send_json(HTTPStatus.OK, asset, send_body=send_body)
            return

        if raw_path == "/api/qr":
            params = parse_qs(parsed.query, keep_blank_values=True)
            asset_id = (params.get("id") or [""])[0]
            if not is_valid_asset_id(asset_id):
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "invalid asset id"},
                    send_body=send_body,
                )
                return
            cfg = self.server.service.config
            target_url = build_gnoweb_url(cfg.gnoweb_base, cfg.pkg_path, f":asset/{asset_id}")
            try:
                svg = render_qr_svg(target_url).encode("utf-8")
            except ValueError as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": str(exc)},
                    send_body=send_body,
                )
                return
            self._send_bytes(
                HTTPStatus.OK,
                svg,
                "image/svg+xml",
                cache_control="public, max-age=3600",
                send_body=send_body,
            )
            return

        if raw_path.startswith("/api/"):
            self._send_json(
                HTTPStatus.NOT_FOUND,
                {"error": "endpoint not found"},
                send_body=send_body,
            )
            return

        self._serve_static(raw_path, send_body=send_body)

    def _serve_static(self, raw_path: str, send_body: bool) -> None:
        decoded = unquote(raw_path)
        if "\x00" in decoded:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid path"}, send_body=send_body)
            return

        rel = "index.html" if decoded in ("", "/") else decoded.lstrip("/")
        if ".." in Path(rel).parts:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden"}, send_body=send_body)
            return

        static_root = self.server.static_dir
        candidate = (static_root / rel).resolve()
        if not candidate.is_relative_to(static_root):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "forbidden"}, send_body=send_body)
            return

        if not candidate.exists() or not candidate.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"}, send_body=send_body)
            return

        ext = candidate.suffix.lower()
        content_type = _MIME_OVERRIDES.get(ext)
        if not content_type:
            guessed, _ = mimetypes.guess_type(str(candidate))
            content_type = guessed or "application/octet-stream"

        cache_control = "no-cache" if ext == ".html" else "public, max-age=3600"
        try:
            data = candidate.read_bytes()
        except OSError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"}, send_body=send_body)
            return

        if candidate == (static_root / "index.html").resolve():
            snapshot = self.server.service.peek_desk()
            if snapshot is not None:
                if snapshot.get("stale"):
                    self.server.service._trigger_async_refresh()
                safe_json = _serialize_bootstrap_json(snapshot)
                tag = f'<script id="stoptag-bootstrap" type="application/json">{safe_json}</script>'
                html_text = data.decode("utf-8")
                if "</body>" in html_text:
                    html_text = html_text.replace("</body>", f"  {tag}\n</body>", 1)
                else:
                    html_text = f"{html_text}\n{tag}"
                data = html_text.encode("utf-8")

        self._send_bytes(
            HTTPStatus.OK,
            data,
            content_type,
            cache_control=cache_control,
            send_body=send_body,
        )


def create_server(
    config: Config | None = None,
    static_dir: Path = STATIC_DIR,
) -> StopTagHTTPServer:
    cfg = config or Config.from_env()
    service = DeskService(cfg)
    return StopTagHTTPServer((cfg.host, cfg.port), service=service, static_dir=static_dir)


def main() -> None:
    cfg = Config.from_env()
    server = create_server(cfg)
    server.service.start_background_refresh()
    print(
        f"StopTag Live QR Desk listening on http://{cfg.host}:{cfg.port} "
        f"(rpc={cfg.rpc_url}, pkg={cfg.pkg_path})",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
