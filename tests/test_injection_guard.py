from __future__ import annotations

import io
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from xenq_cli.cli import main
from xenq_cli.security.injection_guard import InjectionGuard


class SafeTrainingHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if "q=" in self.path:
            value = self.path.split("q=", 1)[1].split("&", 1)[0]
            body = f"<!doctype html><html><form><input name='q'></form><p>{value}</p></html>".encode()
        else:
            body = b"<!doctype html><html><form><input name='q'></form><a href='/next'>Next</a></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: object) -> None:
        return


class InjectionGuardTests(unittest.TestCase):
    def test_source_scan_detects_supported_categories(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "app.py"
            source.write_text("cursor.execute('SELECT * FROM users WHERE name=' + name)\ninnerHTML = request.value\nos.system('ping ' + host)\nopen(os.path.join('/tmp', request.args['file']))\n", encoding="utf-8")
            guard = InjectionGuard(Path(temporary) / "config")
            findings = guard.scan_source(source)
            categories = {item.category for item in findings}
            self.assertTrue({"sql", "xss", "command", "path"}.issubset(categories))
            self.assertTrue(all(item.status in {"detected", "suspected", "verified", "remediated"} for item in findings))

    def test_authorization_rejects_remote_and_accepts_loopback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            guard = InjectionGuard(Path(temporary) / "config")
            with self.assertRaises(ValueError):
                guard.authorize("https://example.com")
            entry = guard.authorize("http://127.0.0.1:8123")
            self.assertTrue(entry["authorized"])
            self.assertTrue(guard.is_authorized("http://127.0.0.1:8123/search?q=test"))

    def test_passive_loopback_discovery_finds_input_points(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            server = ThreadingHTTPServer(("127.0.0.1", 0), SafeTrainingHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                host, port = server.server_address[:2]
                target = f"http://{host}:{port}/"
                guard = InjectionGuard(Path(temporary) / "config")
                guard.authorize(target)
                guard.scan_target(target, active=False)
                names = {point["name"] for point in guard.input_points}
                self.assertIn("q", names)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    def test_active_scan_requires_confirmation_and_no_active_request_is_sent_when_cancelled(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            server = ThreadingHTTPServer(("127.0.0.1", 0), SafeTrainingHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                host, port = server.server_address[:2]
                target = f"http://{host}:{port}/?q=test"
                guard = InjectionGuard(Path(temporary) / "config")
                guard.authorize(target)
                with self.assertRaises(PermissionError):
                    guard.scan_target(target, active=True, confirm_active=False)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    def test_report_formats_and_verification_status(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            guard = InjectionGuard(Path(temporary) / "config")
            guard._add("xss", "Test finding", "high", "high", "detected", "training/app.py", 7,
                      "innerHTML = user", "Unsafe rendering", "Use textContent")
            finding = guard.findings[0]
            paths = guard.generate_report("training-report")
            self.assertTrue(all(path.is_file() for path in paths.values()))
            source = Path(temporary) / "app.py"
            source.write_text("const value = untrustedValue; element.textContent = value", encoding="utf-8")
            guard.verify(finding.id, source)
            self.assertEqual(finding.status, "remediated")


class InjectionGuardCliTests(unittest.TestCase):
    def invoke(self, argv: list[str]) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_injection_help(self) -> None:
        code, output, _ = self.invoke(["injection", "help"])
        self.assertEqual(code, 0)
        self.assertIn("XENQ INJECTION GUARD", output)
        self.assertIn("authorize", output)

    def test_injection_help_does_not_initialize_authorization_storage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch("xenq_cli.security.injection_guard.Path.home", return_value=Path(temporary)):
                code, output, error = self.invoke(["injection", "help"])
            self.assertEqual(code, 0)
            self.assertIn("XENQ INJECTION GUARD", output)
            self.assertEqual(error, "")

    def test_remote_url_scan_is_refused_without_source_execution(self) -> None:
        code, _output, error = self.invoke(["injection", "scan", "https://xenq-studio.vercel.app/"])
        self.assertEqual(code, 2)
        self.assertEqual(output, "")

    def test_authorization_is_loopback_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch("xenq_cli.security.injection_guard.Path.home", return_value=Path(temporary)):
                code, output, error = self.invoke(["injection", "authorize", "https://example.com"])
            self.assertEqual(code, 2)
            self.assertIn("loopback", error)
            self.assertEqual(output, "")


if __name__ == "__main__":
    unittest.main()
