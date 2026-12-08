"""Loopback-only HTTP server for generated XENQ WEB previews."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

MAX_PREVIEW_BYTES = 2_000_000


class PreviewServer(ThreadingHTTPServer):
    """HTTP server exposing only one generated index.html on loopback."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], index_file: Path) -> None:
        resolved = index_file.resolve(strict=True)
        if index_file.is_symlink() or not resolved.is_file():
            raise ValueError("Preview must be a regular, non-symlink index.html file.")
        self.index_file = resolved
        super().__init__(address, PreviewRequestHandler)


class PreviewRequestHandler(BaseHTTPRequestHandler):
    server: PreviewServer

    def _respond(self, include_body: bool) -> None:
        route = urlsplit(self.path).path
        if route not in {"/", "/index.html"}:
            self.send_error(404, "Only the generated XENQ preview page is available.")
            return
        preview = self.server.index_file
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


def make_preview_server(index_file: Path, port: int = 8000) -> PreviewServer:
    if not 0 <= port <= 65_535:
        raise ValueError("Port must be from 0 to 65535.")
    return PreviewServer(("127.0.0.1", port), index_file)
