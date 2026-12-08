from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from xenq_cli.cli import _render_intro, main
from xenq_cli.parser import parse
from xenq_cli.runtime import check_source, execute_source
from xenq_cli.web import render_html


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
        with patch("sys.stdout", stdout), patch("sys.stderr", stderr), patch("pathlib.Path.cwd", return_value=cwd):
            code = main(argv)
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
            with patch("pathlib.Path.cwd", return_value=project):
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
            with patch("pathlib.Path.cwd", return_value=project), patch("xenq_cli.cli._open_preview", return_value=False):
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
