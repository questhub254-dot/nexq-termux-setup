"""Loopback-only HTTP server for generated XENQ WEB previews."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections.abc import Mapping
from urllib.parse import urlsplit

MAX_PREVIEW_BYTES = 2_000_000


class PreviewServer(ThreadingHTTPServer):
    """HTTP server exposing only one generated index.html on loopback."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], index_file: Path | Mapping[str, Path]) -> None:
        supplied = {"/": index_file} if isinstance(index_file, Path) else dict(index_file)
        if not supplied:
            raise ValueError("At least one XENQ preview route is required.")
        route_files: dict[str, Path] = {}
        for route, path in supplied.items():
            if not route.startswith("/") or ".." in route.split("/") or "\\" in route:
                raise ValueError(f"Unsafe preview route: {route}")
            normalized_route = "/" if route == "/" else f"/{route.strip('/')}/"
            resolved = path.resolve(strict=True)
            if path.is_symlink() or not resolved.is_file():
                raise ValueError("Preview routes must reference regular, non-symlink files.")
            if normalized_route in route_files:
                raise ValueError(f"Duplicate normalized preview route: {normalized_route}")
            route_files[normalized_route] = resolved
        self.route_files = route_files
        super().__init__(address, PreviewRequestHandler)


class PreviewRequestHandler(BaseHTTPRequestHandler):
    server: PreviewServer

    def _respond(self, include_body: bool) -> None:
        route = urlsplit(self.path).path
        normalized_route = "/" if route in {"", "/", "/index.html"} else f"/{route.strip('/')}/"
        preview = self.server.route_files.get(normalized_route)
        if preview is None:
            self.send_error(404, "No XENQ page exists at this route.")
            return
        try:
            if preview.is_symlink() or not preview.is_file():
                self.send_error(404, "Preview is no longer available.")
                return
            if preview.stat().st_size > MAX_PREVIEW_BYTES:
                self.send_error(413, "Preview exceeds the local server size limit.")
                return
            body = preview.read_bytes()
        except OSError:
            self.send_error(404, "Preview could not be read.")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if include_body:
            self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        self._respond(include_body=True)

    def do_HEAD(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        self._respond(include_body=False)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[xenq localhost] {format % args}")


def make_preview_server(index_file: Path | Mapping[str, Path], port: int = 8000) -> PreviewServer:
    if not 0 <= port <= 65_535:
        raise ValueError("Port must be from 0 to 65535.")
    return PreviewServer(("127.0.0.1", port), index_file)
