from __future__ import annotations

import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from xenq_cli.cli import _render_intro, _write_web_pages, main
from xenq_cli.parser import parse
from xenq_cli.runtime import check_source, execute_source
from xenq_cli.server import make_preview_server
from xenq_cli.web import render_html, render_site


class RuntimeTests(unittest.TestCase):
    def test_existing_declarations_and_output(self) -> None:
        result = execute_source('qen name : Text @VEX "XENQ"\nzha @ITH "Hello from " name "!" @ORU')
        self.assertEqual(result.output, ["Hello from XENQ!"])
        self.assertEqual(result.errors, [])

    def test_invalid_syntax_reports_source_line(self) -> None:
        result = check_source('qen name : Text @VEX "ok"\nsize title 999')
        self.assertEqual(result.errors[0].line, 2)
        self.assertEqual(result.errors[0].kind, "paint")

    def test_unknown_web_target_is_an_error(self) -> None:
        result = check_source('rang missing "#ff00aa"')
        self.assertIn("Unknown target", result.errors[0].message)

    def test_web_and_paint_render_without_script_or_injection(self) -> None:
        source = '''web page "Test"
web container site
web heading title "<script>alert(1)</script>" in site
back "#10101c"
rang title "#ff55aa"
size title 30
'''
        result = execute_source(source)
        self.assertEqual(result.errors, [])
        html = render_html(result.program, result.styles)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>alert", html)
        self.assertIn("script-src 'none'", html)
        self.assertIn("color:#ff55aa", html)

    def test_multi_page_routes_render_separate_documents_and_real_links(self) -> None:
        source = '''web page login "Login"
web page dashboard "Dashboard"
web container login_nav in login
web link login_to_dashboard "Go to dashboard" to dashboard in login_nav
web link login_to_dashboard_page "Login" to login in login_nav
web heading login_title "Sign in" in login
web heading dashboard_title "Your dashboard" in dashboard
back login "#10101c"
back dashboard "#172333"
'''
        result = execute_source(source)
        self.assertEqual(result.errors, [])
        routes = render_site(result.program, result.styles)
        self.assertEqual(set(routes), {"/", "/dashboard/"})
        self.assertIn('href="dashboard/"', routes["/"])
        self.assertIn("Sign in", routes["/"])
        self.assertNotIn("Your dashboard", routes["/"])
        self.assertIn("Your dashboard", routes["/dashboard/"])
        self.assertIn('href="../"', routes["/dashboard/"])

    def test_localhost_server_serves_preview_and_rejects_other_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            preview = Path(temporary) / "index.html"
            preview.write_text("<!doctype html><h1>Local XENQ site</h1>", encoding="utf-8")
            server = make_preview_server(preview, 0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                host, port = server.server_address[:2]
                self.assertEqual(host, "127.0.0.1")
                with urllib.request.urlopen(f"http://{host}:{port}/", timeout=3) as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn("Local XENQ site", response.read().decode())
                    self.assertEqual(response.headers["Cache-Control"], "no-store")
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(f"http://{host}:{port}/secret", timeout=3)
                self.assertEqual(error.exception.code, 404)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    def test_localhost_server_serves_distinct_page_routes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "index.html"
            dashboard_dir = root / "dashboard"
            dashboard_dir.mkdir()
            dashboard = dashboard_dir / "index.html"
            home.write_text('<a href="dashboard/">Dashboard</a>', encoding="utf-8")
            dashboard.write_text("<h1>Dashboard route</h1><a href=\"../\">Home</a>", encoding="utf-8")
            server = make_preview_server({"/": home, "/dashboard/": dashboard}, 0)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                host, port = server.server_address[:2]
                with urllib.request.urlopen(f"http://{host}:{port}/dashboard/", timeout=3) as response:
                    self.assertIn("Dashboard route", response.read().decode())
                with urllib.request.urlopen(f"http://{host}:{port}/dashboard", timeout=3) as response:
                    self.assertIn("Dashboard route", response.read().decode())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)

    def test_five_page_example_renders_five_real_routes_and_navigation(self) -> None:
        example = Path(__file__).parents[1] / "examples" / "five-page-workspace" / "main.xq"
        result = execute_source(example.read_text(encoding="utf-8"))
        self.assertEqual(result.errors, [])
        routes = render_site(result.program, result.styles)
        self.assertEqual(set(routes), {"/", "/dashboard/", "/profile/", "/notepad/", "/trash/"})
        self.assertIn('href="dashboard/"', routes["/"])
        self.assertIn('href="../"', routes["/dashboard/"])
        self.assertIn("IDENTITY GATE", routes["/"])
        self.assertNotIn("DASHBOARD</h1>", routes["/"])
        self.assertIn("DASHBOARD</h1>", routes["/dashboard/"])
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            source = project / "main.xq"
            source.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            files = _write_web_pages(source, result)
            self.assertEqual(set(files), set(routes))
            self.assertTrue((project / ".xenq" / "site" / "main" / "dashboard" / "index.html").is_file())
            dashboard_file = files["/dashboard/"].read_text(encoding="utf-8")
            self.assertIn('href="../"', dashboard_file)

    def test_unsupported_statement_is_not_executed(self) -> None:
        result = execute_source('shell "echo unsafe"')
        self.assertEqual(result.output, [])
        self.assertIn("Unknown XENQ statement", result.errors[0].message)

    def test_paint_conflict_is_a_warning_last_valid_value_wins(self) -> None:
        result = execute_source('web heading title "Title"\nrang title "#ffffff"\nrang title "#ff55aa"')
        self.assertEqual(result.styles["title"]["color"], "#ff55aa")
        self.assertEqual(len(result.warnings), 1)

    def test_rejects_bad_web_parent(self) -> None:
        result = parse('web paragraph text "Not a container"\nweb heading title "Title" in text')
        self.assertTrue(any("must be a container" in item.message for item in result.diagnostics))


class CliTests(unittest.TestCase):
    def invoke(self, argv: list[str], cwd: Path) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        previous_cwd = Path.cwd()
        os.chdir(cwd)
        try:
            with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
                code = main(argv)
        finally:
            os.chdir(previous_cwd)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_version_and_help(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cwd = Path(temporary)
            code, output, _ = self.invoke(["--version"], cwd)
            self.assertEqual(code, 0)
            self.assertIn("XENQ Runtime v", output)
            code, output, _ = self.invoke(["help"], cwd)
            self.assertEqual(code, 0)
            self.assertIn("xenq run <file.xq>", output)

    def test_run_serve_options_are_routed_to_localhost_mode(self) -> None:
        with patch("xenq_cli.cli._run", return_value=0) as run:
            self.assertEqual(main(["run", "main.xq", "--serve", "--port", "8123"]), 0)
        run.assert_called_once_with("main.xq", serve_web=True, port=8123)
        with patch("xenq_cli.cli._serve", return_value=0) as serve:
            self.assertEqual(main(["serve", "site.xq", "--port", "8124"]), 0)
        serve.assert_called_once_with("site.xq", port=8124)
        with patch("xenq_cli.cli._serve", return_value=0) as serve:
            self.assertEqual(main(["serve", "--port", "0"]), 0)
        serve.assert_called_once_with("main.xq", port=0)

    def test_alien_intro_has_symbols_and_optional_terminal_color(self) -> None:
        plain = _render_intro(False)
        colored = _render_intro(True)
        self.assertIn("⟐", plain)
        self.assertIn("XENQ LANGUAGE", plain)
        self.assertNotIn("\033[", plain)
        self.assertIn("\033[38;2;66;228;227m", colored)
        self.assertIn("\033[0m", colored)

    def test_new_run_check_from_another_working_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            code, output, _ = self.invoke(["new", "test-project"], root)
            project = root / "test-project"
            self.assertEqual(code, 0, output)
            self.assertTrue((project / "main.xq").is_file())
            self.assertTrue((project / "README.md").is_file())
            self.assertTrue((project / "xenq.config").is_file())
            code, output, _ = self.invoke(["run", "main.xq"], project)
            self.assertEqual(code, 0)
            self.assertEqual(output.splitlines()[0], "Hello from XENQ!")
            code, output, _ = self.invoke(["check", "main.xq"], project)
            self.assertEqual(code, 0)
            self.assertIn("Syntax OK", output)

    def test_new_website_generates_browser_preview(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            code, _, _ = self.invoke(["new", "site", "--website"], root)
            project = root / "site"
            self.assertEqual(code, 0)
            self.assertEqual(json.loads((project / "xenq.config").read_text())["kind"], "website")
            with patch("xenq_cli.cli._open_preview", return_value=False):
                code, output, _ = self.invoke(["run", "main.xq"], project)
            self.assertEqual(code, 0)
            self.assertTrue((project / ".xenq" / "site" / "main" / "index.html").is_file())
            self.assertIn("preview written", output)

    def test_init_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "README.md").write_text("keep", encoding="utf-8")
            code, _, error = self.invoke(["init"], root)
            self.assertEqual(code, 2)
            self.assertIn("Refusing to overwrite", error)
            self.assertEqual((root / "README.md").read_text(encoding="utf-8"), "keep")

    def test_init_creates_project_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            code, output, _ = self.invoke(["init"], root)
            self.assertEqual(code, 0, output)
            self.assertTrue((root / "main.xq").is_file())
            self.assertTrue((root / "README.md").is_file())
            self.assertEqual(json.loads((root / "xenq.config").read_text())["kind"], "program")

    def test_repl_executes_xenq_and_exits_cleanly(self) -> None:
        answers = iter(['qen name : Text @VEX "XENQ"', 'zha @ITH "Hello " name @ORU', 'history', 'exit'])
        output = io.StringIO()
        with patch("builtins.input", side_effect=lambda prompt: next(answers) if prompt == "XENQ > " else ""), patch("sys.stdout", output):
            code = main([])
        self.assertEqual(code, 0)
        self.assertIn("Hello XENQ", output.getvalue())
        self.assertIn("2: zha @ITH", output.getvalue())
        self.assertIn("Goodbye", output.getvalue())

    def test_repl_explains_cli_commands_belong_at_shell_prompt(self) -> None:
        answers = iter(["xenq new my-project", "new my-project", "exit"])
        output = io.StringIO()
        errors = io.StringIO()
        with patch("builtins.input", side_effect=lambda prompt: next(answers) if prompt == "XENQ > " else ""), patch("sys.stdout", output), patch("sys.stderr", errors):
            code = main([])
        self.assertEqual(code, 0)
        self.assertIn("Termux shell commands", output.getvalue())
        self.assertEqual(errors.getvalue(), "")

    def test_repl_numbered_menu(self) -> None:
        answers = iter(["menu", "5", "7"])
        output = io.StringIO()
        with patch("builtins.input", side_effect=lambda prompt: next(answers) if prompt == "XENQ > " else ""), patch("sys.stdout", output):
            code = main([])
        self.assertEqual(code, 0)
        self.assertIn("AVAILABLE XENQ TOOLS", output.getvalue())
        self.assertIn("XENQ INJECTION GUARD", output.getvalue())
        self.assertIn("Goodbye", output.getvalue())

    def test_studio_reports_unconfigured(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(os.environ, {"XENQ_STUDIO_URL": "", "XDG_CONFIG_HOME": temporary}, clear=False):
                code, output, _ = self.invoke(["studio"], Path(temporary))
            self.assertEqual(code, 1)
            self.assertIn("not configured", output)

    def test_missing_and_wrong_extension_return_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            code, _, error = self.invoke(["run", "missing.xq"], root)
            self.assertEqual(code, 2)
            self.assertIn("File not found", error)
            (root / "file.txt").write_text("zha @ITH hello @ORU", encoding="utf-8")
            code, _, error = self.invoke(["run", "file.txt"], root)
            self.assertEqual(code, 2)
            self.assertIn(".xq extension", error)

    def test_run_does_not_modify_source_and_bounds_large_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "main.xq"
            original = b'zha @ITH "read only" @ORU\n'
            source.write_bytes(original)
            code, output, _ = self.invoke(["run", "main.xq"], root)
            self.assertEqual(code, 0)
            self.assertIn("read only", output)
            self.assertEqual(source.read_bytes(), original)
            source.write_text(" " * 250_001, encoding="utf-8")
            code, _, error = self.invoke(["check", "main.xq"], root)
            self.assertEqual(code, 2)
            self.assertIn("character limit", error)


if __name__ == "__main__":
    unittest.main()
