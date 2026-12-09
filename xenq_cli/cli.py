"""Command-line interface for XENQ on Termux and other Python 3 systems."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
import webbrowser
from pathlib import Path

from . import __version__
from .runtime import ExecutionResult, check_source, execute_source, read_source_file, run_file
from .server import make_preview_server
from .security.injection_guard import CATEGORIES, InjectionGuard
from .web import render_site

STARTER = '''// A small XENQ program
qen name : Text @VEX "XENQ"
zha @ITH "Hello from " name "!" @ORU
'''
WEBSITE_STARTER = '''// XENQ WEB + PAINT starter. Run with: xenq serve main.xq
web page "My XENQ Website"
web container site
web heading brand "MY WEBSITE" in site
web paragraph tagline "Create beyond limits." in site
web container card in site
web paragraph message "Built with XENQ WEB and styled by XENQ PAINT." in card
web button action "EXPLORE" in card

back "#10101c"
width site 720
space site gap 20
rang brand "#ff55aa"
size brand 34
font brand "Orbitron"
glow brand "#ff3399" 18
back card "#1c1b2b"
space card padding 24
round card 16
bord card "#49304d" 1
shadow card "#090711" 18
rang message "#e4ddec"
back action "#e83e9a"
round action 9
'''
HELP = f'''XENQ Runtime v{__version__}

Usage:
  xenq                       Start the interactive XENQ terminal
  xenq run <file.xq>         Run a XENQ program
    xenq run <file.xq> --serve Run and serve its WEB page on localhost
    xenq serve [file.xq]       Serve a WEB page on localhost until Ctrl+C
  xenq new <name>            Create a project (use --website for WEB starter)
  xenq init                  Initialize the current directory
  xenq check <file.xq>       Check syntax without running the program
  xenq studio                Open the configured XENQ Studio URL
  xenq config studio-url URL Save a Studio URL for `xenq studio`
  xenq update                Check for a verified update source
  xenq uninstall             Remove installed runtime after confirmation
  xenq --version             Show the runtime version
  xenq help                  Show this help

Interactive commands: menu/tools, 1-7, help, clear, history, reset, run <file.xq>, check <file.xq>, serve [file.xq], exit

XENQ INJECTION GUARD commands:
  xenq injection             Show XENQ INJECTION GUARD help
  xenq injection scan        Scan source and/or an authorized loopback target
  xenq injection sql         Scan SQL-injection patterns
  xenq injection xss         Scan cross-site scripting patterns
  xenq injection command     Scan command-injection patterns
  xenq injection nosql       Scan NoSQL-injection patterns
  xenq injection report      Generate TXT, JSON and HTML reports
  xenq injection verify ID   Verify or mark a finding remediated
  xenq injection authorize URL Authorize a loopback training target
'''
PROJECT_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class CliError(Exception):
    """An expected user-facing CLI error."""


def _print_diagnostics(result: ExecutionResult) -> None:
    for diagnostic in result.program.diagnostics:
        prefix = "WARNING" if diagnostic.severity == "warning" else "ERROR"
        print(f"{prefix}: {diagnostic}", file=sys.stderr if diagnostic.severity == "error" else sys.stdout)


def _validate_result(result: ExecutionResult) -> bool:
    _print_diagnostics(result)
    return not result.errors


def _safe_project_path(name: str, parent: Path) -> Path:
    if not PROJECT_NAME.fullmatch(name) or name in {".", ".."}:
        raise CliError("Project name must be 1–64 letters, numbers, hyphens, or underscores, and start with a letter or number.")
    root = parent.resolve()
    target = root / name
    if target.exists() or target.is_symlink():
        raise CliError(f"Refusing to overwrite existing path: {target}")
    if target.resolve().parent != root:
        raise CliError("Project path must remain inside the current directory.")
    return target


def _create_project(destination: Path, website: bool = False) -> None:
    staging = destination.parent / f".xenq-create-{destination.name}-{os.getpid()}"
    if staging.exists() or staging.is_symlink():
        raise CliError(f"Refusing to overwrite existing staging path: {staging}")
    try:
        staging.mkdir(mode=0o700)
        source = WEBSITE_STARTER if website else STARTER
        (staging / "main.xq").write_text(source, encoding="utf-8")
        (staging / "README.md").write_text(
            f"# {destination.name}\n\nCreated with XENQ Runtime v{__version__}.\n\nRun the program with `xenq run main.xq`.\n",
            encoding="utf-8",
        )
        config = {"name": destination.name, "version": 1, "kind": "website" if website else "program"}
        (staging / "xenq.config").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        staging.rename(destination)
    except OSError:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _project_file(path_value: str) -> Path:
    path = Path(path_value).expanduser()
    if path.suffix.lower() != ".xq":
        raise CliError("XENQ source files must use the .xq extension.")
    if not path.exists():
        raise CliError(f"File not found: {path_value}")
    if path.is_dir():
        raise CliError(f"Expected a file, but got a directory: {path_value}")
    return path


def _preview_path(source: Path) -> Path:
    cwd = Path.cwd().resolve()
    base = cwd / ".xenq"
    site_root = base / "site"
    for candidate in (base, site_root):
        if candidate.is_symlink():
            raise CliError(f"Refusing to write through symlink: {candidate}")
        if candidate.exists() and not candidate.is_dir():
            raise CliError(f"Expected a directory: {candidate}")
    output_dir = site_root / source.stem
    if output_dir.exists() and output_dir.is_symlink():
        raise CliError(f"Refusing to write through symlink: {output_dir}")
    resolved = output_dir.resolve()
    if cwd not in resolved.parents:
        raise CliError("Preview path must remain inside the current directory.")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "index.html"
    if output_file.is_symlink() or (output_file.exists() and not output_file.is_file()):
        raise CliError(f"Refusing to overwrite unsafe preview path: {output_file}")
    return output_file


def _open_preview(path: Path) -> bool:
    url = path.resolve().as_uri()
    for command in ("termux-open", "termux-open-url", "xdg-open"):
        executable = shutil.which(command)
        if not executable:
            continue
        try:
            import subprocess
            subprocess.Popen([executable, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError:
            continue
    try:
        return webbrowser.open(url)
    except (OSError, webbrowser.Error):
        return False



def _open_url(url: str) -> bool:
    for command in ("termux-open-url", "xdg-open"):
        executable = shutil.which(command)
        if not executable:
            continue
        try:
            import subprocess
            subprocess.Popen([executable, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError:
            continue
    try:
        return webbrowser.open(url)
    except (OSError, webbrowser.Error):
        return False


def _write_web_pages(source_path: Path, result: ExecutionResult) -> dict[str, Path]:
    if not result.has_web:
        raise CliError("This XENQ file has no WEB elements. Add `web page` and a `web container` before serving it.")
    if result.errors:
        raise CliError("The WEB preview cannot start while the source has errors.")
    root_index = _preview_path(source_path)
    site_root = root_index.parent
    route_files: dict[str, Path] = {}
    for route, document in render_site(result.program, result.styles).items():
        if route == "/":
            output_path = root_index
        else:
            segments = route.strip("/").split("/")
            output_dir = site_root.joinpath(*segments)
            resolved_dir = output_dir.resolve()
            if site_root.resolve() not in resolved_dir.parents:
                raise CliError(f"Route output escapes the preview directory: {route}")
            if output_dir.exists() and output_dir.is_symlink():
                raise CliError(f"Refusing to write through symlink: {output_dir}")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / "index.html"
        if output_path.is_symlink() or (output_path.exists() and not output_path.is_file()):
            raise CliError(f"Refusing to overwrite unsafe preview path: {output_path}")
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=output_path.parent, prefix=".index-", suffix=".tmp", delete=False
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                temporary_file.write(document)
            os.replace(temporary_path, output_path)
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
        route_files[route] = output_path
    return route_files


def _write_web_preview(source_path: Path, result: ExecutionResult) -> Path:
    return _write_web_pages(source_path, result)["/"]


def _serve_result(source_path: Path, result: ExecutionResult, port: int, open_browser: bool) -> int:
    valid = _validate_result(result)
    if not valid:
        return 1
    if not result.has_web:
        print("xenq: this file has no WEB elements; add `web page` and WEB elements before serving it.", file=sys.stderr)
        return 2
    for line in result.output:
        print(line)
    try:
        routes = _write_web_pages(source_path, result)
        server = make_preview_server(routes, port)
    except (CliError, OSError, ValueError) as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2

    host, bound_port = server.server_address[:2]
    url = f"http://{host}:{bound_port}/"
    print(f"XENQ website is running at {url}", flush=True)
    print("Keep Termux open while the site is running. Press Ctrl+C to stop the server.", flush=True)
    if open_browser and not _open_url(url):
        print("Could not open the browser automatically. Enter the URL above in Android Chrome.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nXENQ local website stopped.")
    finally:
        server.server_close()
    return 0


def _serve(path_value: str = "main.xq", port: int = 8000, open_browser: bool = True) -> int:
    try:
        source_path = _project_file(path_value)
        result = run_file(source_path)
    except (CliError, OSError, ValueError) as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    return _serve_result(source_path, result, port, open_browser)


def _run(path_value: str, open_browser: bool = True, serve_web: bool = False, port: int = 8000) -> int:
    try:
        source_path = _project_file(path_value)
        result = run_file(source_path)
    except (CliError, OSError, ValueError) as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    if serve_web:
        return _serve_result(source_path, result, port, open_browser)
    valid = _validate_result(result)
    if valid:
        for line in result.output:
            print(line)
    if result.has_web:
        if not valid:
            print("WEB preview skipped because the source has errors.", file=sys.stderr)
        else:
            try:
                preview = _write_web_preview(source_path, result)
                print(f"XENQ WEB preview written to {preview}")
                if open_browser and not _open_preview(preview):
                    print("Could not open a browser automatically. Open the preview file shown above in Android Chrome.")
            except (CliError, OSError) as error:
                print(f"xenq: could not write the WEB preview: {error}", file=sys.stderr)
                return 2
    return 1 if not valid else 0


def _check(path_value: str) -> int:
    try:
        source_path = _project_file(path_value)
        result = check_source(read_source_file(source_path))
    except (CliError, OSError, UnicodeError, ValueError) as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    if not _validate_result(result):
        return 1
    suffix = f" ({len(result.program.statements)} statements)" if result.program.statements else ""
    print(f"Syntax OK: {source_path}{suffix}")
    return 0


def _config_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "xenq" / "config.json"


def _ensure_safe_config_path(path: Path) -> None:
    if path.parent.is_symlink() or path.is_symlink():
        raise CliError(f"Refusing to read or write configuration through a symlink: {path}")


def _read_config() -> dict[str, str]:
    path = _config_path()
    try:
        _ensure_safe_config_path(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        value = data.get("studio_url") if isinstance(data, dict) else None
        return {"studio_url": value} if isinstance(value, str) and len(value) <= 2_048 else {}
    except (FileNotFoundError, json.JSONDecodeError, UnicodeError, OSError):
        return {}


def _valid_studio_url(value: str) -> bool:
    if any(character.isspace() or ord(character) < 32 for character in value) or "\\" in value:
        return False
    try:
        parsed = urllib.parse.urlparse(value)
        return parsed.scheme in {"https", "http"} and bool(parsed.hostname) and parsed.port != 0 and not parsed.username and not parsed.password
    except ValueError:
        return False


def _studio(url_value: str | None = None) -> int:
    try:
        config = _read_config()
    except CliError as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    url = url_value or os.environ.get("XENQ_STUDIO_URL") or config.get("studio_url")
    if not url:
        print("XENQ Studio is not configured. Set XENQ_STUDIO_URL or run `xenq config studio-url https://your-studio.example`.")
        return 1
    if not _valid_studio_url(url):
        print("xenq: Studio URL must be an http:// or https:// URL without embedded credentials.", file=sys.stderr)
        return 2
    opener = shutil.which("termux-open-url") or shutil.which("xdg-open")
    if opener:
        try:
            import subprocess
            subprocess.Popen([opener, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"Opening XENQ Studio: {url}")
            return 0
        except OSError as error:
            print(f"xenq: could not open browser: {error}", file=sys.stderr)
            return 2
    if webbrowser.open(url):
        print(f"Opening XENQ Studio: {url}")
        return 0
    print("No browser opener found. Install Termux:API or open this URL manually:")
    print(url)
    return 1


def _uninstall() -> int:
    prefix = os.environ.get("PREFIX")
    if not prefix:
        print("xenq: PREFIX is not set; refusing to guess which installation to remove.", file=sys.stderr)
        return 2
    expected_home = Path(prefix) / "share" / "xenq"
    configured_home = Path(os.environ.get("XENQ_HOME", expected_home))
    launcher = Path(prefix) / "bin" / "xenq"
    if (configured_home.absolute() != expected_home.absolute() or expected_home.is_symlink()
            or launcher.is_symlink() or (launcher.exists() and not launcher.is_file())):
        print("xenq: installation path does not match PREFIX; refusing to remove files.", file=sys.stderr)
        return 2
    try:
        answer = input(f"Remove XENQ runtime at {expected_home} and launcher {launcher}? User projects will not be deleted. [y/N] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nUninstall cancelled.")
        return 0
    if answer not in {"y", "yes"}:
        print("Uninstall cancelled.")
        return 0
    try:
        shutil.rmtree(expected_home)
        if launcher.is_file():
            launcher.unlink()
    except OSError as error:
        print(f"xenq: uninstall incomplete: {error}", file=sys.stderr)
        return 2
    print("XENQ runtime and launcher removed. Your projects were left untouched.")
    return 0


def _render_intro(use_color: bool) -> str:
    reset = "\033[0m"

    def color(value: str, code: str) -> str:
        return f"\033[{code}m{value}{reset}" if use_color else value

    cyan = "38;2;66;228;227"
    magenta = "38;2;255;85;170"
    dim = "38;2;113;151;160"
    lines = [
        color("╔══════════════════════════════════════════════╗", cyan),
        color("║  ⟐  ◇  ⌬   X E N Q   ⌬  ◇  ⟐                 ║", magenta),
        color("║       ░▒▓  XENQ LANGUAGE  ▓▒░                ║", cyan),
        color("║   ⬡  CREATE BEYOND LIMITS  ⬡                 ║", magenta),
        color("╚══════════════════════════════════════════════╝", cyan),
        "",
        color(f"  ⟡  XENQ Runtime v{__version__}  ⟡", cyan),
        color("  Type help for commands · exit to close", dim),
        "",
    ]
    return "\n".join(lines)


def _print_intro() -> None:
    try:
        color_enabled = (
            sys.stdout.isatty()
            and os.environ.get("TERM", "") != "dumb"
            and not os.environ.get("NO_COLOR")
        )
    except (AttributeError, OSError):
        color_enabled = False
    print(_render_intro(color_enabled))


def _print_tool_menu() -> None:
    colored = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    cyan = "\033[38;2;66;228;227m" if colored else ""
    magenta = "\033[38;2;255;85;170m" if colored else ""
    reset = "\033[0m" if colored else ""
    print(f"\n{cyan}AVAILABLE XENQ TOOLS{reset}")
    print(f"  {magenta}1){reset} XENQ Language terminal")
    print(f"  {magenta}2){reset} Run main.xq")
    print(f"  {magenta}3){reset} Check main.xq")
    print(f"  {magenta}4){reset} Serve website locally")
    print(f"  {magenta}5){reset} XENQ INJECTION GUARD")
    print(f"  {magenta}6){reset} XENQ Studio")
    print(f"  {magenta}7){reset} Exit")
    print(f"  {magenta}menu){reset} Show this menu again")


def _interactive() -> int:
    try:
        import readline  # noqa: F401 - enables terminal arrow-key history when available
        readline.set_auto_history(True)
    except ImportError:
        pass
    _print_intro()
    _print_tool_menu()
    session: list[str] = []
    previous_output_count = 0
    history: list[str] = []
    shown_diagnostics: set[str] = set()
    while True:
        try:
            line = input("XENQ > ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0
        stripped = line.strip()
        if not stripped:
            continue
        command = stripped.lower()
        if command in {"exit", "quit"}:
            print("Goodbye.")
            return 0
        if command == "help":
            print("Enter XENQ statements directly. Built-ins: help, clear, history, reset, run <file.xq> [--serve], check <file.xq>, serve [file.xq], exit.")
            print('Example: zha @ITH "Hello from XENQ!" @ORU')
            continue
        if command in {"clear", "cls"}:
            print("\033[2J\033[H", end="", flush=True)
            continue
        if command == "history":
            for index, item in enumerate(history, start=1):
                print(f"{index}: {item}")
            continue
        if command == "reset":
            session.clear()
            history.clear()
            previous_output_count = 0
            shown_diagnostics.clear()
            print("Session variables cleared.")
            continue
        if command.startswith("run "):
            parts = stripped.split()
            if len(parts) == 2:
                _run(parts[1])
            elif len(parts) in {3, 5} and parts[2] == "--serve":
                port = 8000
                if len(parts) == 5 and parts[3] == "--port" and parts[4].isdigit():
                    port = int(parts[4])
                elif len(parts) == 5:
                    print("Usage: run <file.xq> [--serve [--port PORT]]", file=sys.stderr)
                    continue
                _run(parts[1], serve_web=True, port=port)
            else:
                print("Usage: run <file.xq> [--serve [--port PORT]]", file=sys.stderr)
            continue
        if command.startswith("check "):
            _check(stripped[6:].strip())
            continue
        if command.startswith("studio"):
            _studio()
            continue
        if command == "serve" or command.startswith("serve "):
            parts = stripped.split()
            if len(parts) == 1:
                _serve()
            elif len(parts) == 2 and parts[1] != "--port":
                _serve(parts[1])
            elif len(parts) == 3 and parts[1] == "--port" and parts[2].isdigit():
                _serve(port=int(parts[2]))
            elif len(parts) == 4 and parts[2] == "--port" and parts[3].isdigit():
                _serve(parts[1], port=int(parts[3]))
            else:
                print("Usage: serve [file.xq] [--port PORT]", file=sys.stderr)
            continue
        if command.startswith("xenq ") or command.startswith("new ") or command == "init" or command.startswith("init "):
            print("These are Termux shell commands, not XENQ statements. Type `exit`, then run the command at the normal `$` prompt.")
            print("Example: xenq new my-project")
            continue
        if command.startswith("injection"):
            print("XENQ INJECTION GUARD is a Termux shell command suite.")
            print("Exit the REPL, then run: xenq injection help")
            continue
        if command in {"menu", "tools", "0", "1", "2", "3", "4", "5", "6", "7"}:
            if command in {"menu", "tools"}:
                _print_tool_menu()
            elif command == "1":
                print("XENQ Language terminal is active. Enter XENQ statements or built-ins here.")
            elif command == "2":
                _run("main.xq")
            elif command == "3":
                _check("main.xq")
            elif command == "4":
                _serve()
            elif command == "5":
                _injection_help()
            elif command == "6":
                _studio()
            elif command == "7":
                print("Goodbye.")
                return 0
            elif command == "0":
                print("0 is not a menu action. Type menu or choose 1-7.")
            continue
        try:
            selection = int(command)
        except ValueError:
            pass
        else:
            if 1 <= selection <= 7:
                if selection == 1:
                    _interactive()
                if selection == 2:
                    _run("main.xq")
                if selection == 3:
                    _check("main.xq")
                if selection == 4:
                    _serve("main.xq")
                if selection == 5:
                    _injection_command("help", [])
                if selection == 6:
                    _studio()
                if selection == 7:
                    print("Goodbye.")
                    return 0
                continue
        history.append(stripped)
        candidate = [*session, stripped]
        result = execute_source("\n".join(candidate))
        unseen = [item for item in result.program.diagnostics if str(item) not in shown_diagnostics]
        for item in unseen:
            prefix = "WARNING" if item.severity == "warning" else "ERROR"
            print(f"{prefix}: {item}", file=sys.stderr if item.severity == "error" else sys.stdout)
            if item.severity == "warning":
                shown_diagnostics.add(str(item))
        if any(item.severity == "error" for item in unseen):
            continue
        session.append(stripped)
        for value in result.output[previous_output_count:]:
            print(value)
        previous_output_count = len(result.output)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="xenq", add_help=False, description="XENQ language command-line runtime")
    parser.add_argument("--version", action="store_true", help="show runtime version")
    parser.add_argument("command", nargs="?")
    parser.add_argument("argument", nargs="?")
    parser.add_argument("extra", nargs="*")
    parser.add_argument("--website", action="store_true", help="create a XENQ WEB starter")
    parser.add_argument("--serve", action="store_true", help="serve a WEB page on localhost while xenq run is active")
    parser.add_argument("--port", type=int, default=8000, help="localhost preview port")
    parser.add_argument("--active", action="store_true", help="enable explicit loopback active reflection checks")
    parser.add_argument("--confirm-active", action="store_true", help="confirm active loopback testing")
    parser.add_argument("--target", help="authorized loopback target URL")
    parser.add_argument("--source", help="source file or directory to inspect")
    parser.add_argument("--name", help="security report name")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    command = args.command
    if args.version or command in {"--version", "-V"}:
        print(f"XENQ Runtime v{__version__}")
        return 0
    if command in {None, ""}:
        return _interactive()
    if command in {"help", "-h", "--help"}:
        print(HELP, end="")
        return 0
    try:
        if args.website and command not in {"new", "init"}:
            raise CliError("The --website option is only valid with `xenq new` or `xenq init`.")
        if command == "injection":
            extra = list(args.extra)
            if args.active:
                extra.append("--active")
            if args.confirm_active:
                extra.append("--confirm-active")
            if args.target:
                extra.extend(["--target", args.target])
            if args.source:
                extra.extend(["--source", args.source])
            if args.name:
                extra.extend(["--name", args.name])
            return _injection_command(args.argument, extra)
        if command == "run":
            if (not args.argument or args.extra or (args.port != 8000 and not args.serve)):
                raise CliError("Usage: xenq run <file.xq> [--serve] [--port PORT]")
            if not 0 <= args.port <= 65_535:
                raise CliError("Port must be from 0 to 65535.")
            return _run(args.argument, serve_web=args.serve, port=args.port)
        if command == "serve":
            if args.website or args.serve or args.extra or (args.argument and not args.argument.lower().endswith(".xq")):
                raise CliError("Usage: xenq serve [file.xq] [--port PORT]")
            if not 0 <= args.port <= 65_535:
                raise CliError("Port must be from 0 to 65535.")
            return _serve(args.argument or "main.xq", port=args.port)
        if command == "check":
            if not args.argument or args.extra:
                raise CliError("Usage: xenq check <file.xq>")
            return _check(args.argument)
        if command == "new":
            if not args.argument:
                raise CliError("Usage: xenq new <project-name> [--website]")
            website = args.website
            if args.extra:
                raise CliError("Unexpected arguments. Usage: xenq new <project-name> [--website]")
            destination = _safe_project_path(args.argument, Path.cwd())
            _create_project(destination, website)
            print(f"Created XENQ {'website' if website else 'project'}: {destination}")
            print(f"Next: cd {destination.name} && xenq run main.xq")
            return 0
        if command == "init":
            if args.argument or args.extra:
                raise CliError("Usage: xenq init [--website]")
            website = args.website
            paths = [Path.cwd() / name for name in ("main.xq", "README.md", "xenq.config")]
            existing = [path.name for path in paths if path.exists() or path.is_symlink()]
            if existing:
                raise CliError(f"Refusing to overwrite existing project file(s): {', '.join(existing)}")
            source = WEBSITE_STARTER if website else STARTER
            config = {"name": Path.cwd().name, "version": 1, "kind": "website" if website else "program"}
            contents = [source, f"# {Path.cwd().name}\n\nRun with `xenq run main.xq`.\n", json.dumps(config, indent=2) + "\n"]
            created: list[Path] = []
            try:
                for path, content in zip(paths, contents):
                    with path.open("x", encoding="utf-8") as file:
                        file.write(content)
                    created.append(path)
            except OSError:
                for path in created:
                    path.unlink(missing_ok=True)
                raise
            print("Initialized XENQ project in the current directory.")
            return 0
        if command == "studio":
            if args.extra:
                raise CliError("Usage: xenq studio [https://studio-url]")
            return _studio(args.argument)
        if command == "config":
            if args.argument != "studio-url" or len(args.extra) != 1:
                raise CliError("Usage: xenq config studio-url <https://studio-url>")
            url = args.extra[0]
            if not _valid_studio_url(url):
                raise CliError("Studio URL must be an http:// or https:// URL without embedded credentials.")
            path = _config_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            config = _read_config()
            config["studio_url"] = url
            path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
            print(f"Saved Studio URL in {path}")
            return 0
        if command == "update":
            print("No verified XENQ release source is configured. Update was not attempted.")
            print("Install a reviewed release using the official install.sh from a trusted source.")
            return 1
        if command == "uninstall":
            if args.argument or args.extra:
                raise CliError("Usage: xenq uninstall")
            return _uninstall()
    except CliError as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"xenq: filesystem error: {error}", file=sys.stderr)
        return 2
    print(f"xenq: unknown command {command!r}. Run `xenq help` for usage.", file=sys.stderr)
    return 2


def _injection_help() -> None:
    print("XENQ INJECTION GUARD")
    print("Defensive injection assessment for source code and explicitly authorized loopback targets.")
    print("Supported: SQL, XSS, command, NoSQL, LDAP, XML/XXE, SSTI, path traversal, header injection, SSRF")
    print("")
    print("xenq injection scan [--source PATH] [--target http://127.0.0.1:8000] [--active --confirm-active]")
    print("xenq injection sql|xss|command|nosql|ldap|xml|ssti|path|header|ssrf [--source PATH] [--target URL] [--active --confirm-active]")
    print("xenq injection authorize <http://127.0.0.1:PORT>")
    print("xenq injection report [--name NAME]")
    print("xenq injection verify <FINDING-ID> [--source PATH]")
    print("")
    print("Authorization is explicit, loopback-only, and stored in ~/.config/xenq. Active checks require --confirm-active.")


def _parse_injection_options(tokens: list[str]) -> dict[str, object]:
    options: dict[str, object] = {"target": None, "source": None, "active": False,
                                  "confirm_active": False, "name": None, "positional": []}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--active":
            options["active"] = True
        elif token == "--confirm-active":
            options["confirm_active"] = True
        elif token in {"--target", "--source", "--name"}:
            if index + 1 >= len(tokens):
                raise CliError(f"{token} requires a value.")
            key = token[2:].replace("-", "_")
            options[key] = tokens[index + 1]
            index += 1
        elif token.startswith("--target="):
            options["target"] = token.split("=", 1)[1]
        elif token.startswith("--source="):
            options["source"] = token.split("=", 1)[1]
        elif token.startswith("--name="):
            options["name"] = token.split("=", 1)[1]
        elif token.startswith("-"):
            raise CliError(f"Unknown XENQ INJECTION GUARD option: {token}")
        else:
            positional = options["positional"]
            assert isinstance(positional, list)
            positional.append(token)
        index += 1
    return options


def _injection_confirm_active() -> bool:
    try:
        answer = input("Active testing is limited to authorized loopback targets and harmless reflection probes. Type AUTHORIZED to continue: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("Active testing cancelled.")
        return False
    return answer == "AUTHORIZED"


def _print_injection_findings(findings: list[object]) -> None:
    if not findings:
        print("No findings recorded.")
        return
    for finding in findings:
        print(f"[{getattr(finding, 'severity').upper()}] {getattr(finding, 'id')} {getattr(finding, 'title')}")
        print(f"  Category: {getattr(finding, 'category')}  Confidence: {getattr(finding, 'confidence')}  Status: {getattr(finding, 'status')}")
        print(f"  Location: {getattr(finding, 'location')}" + (f" line {getattr(finding, 'line')}" if getattr(finding, 'line') else ""))
        print(f"  Remediation: {getattr(finding, 'remediation')}")


def _injection_command(action: str | None, extra: list[str]) -> int:
    try:
        if action in {None, "help", "--help", "-h"}:
            _injection_help()
            return 0
        guard = InjectionGuard()
        if action == "authorize":
            options = _parse_injection_options(extra)
            positional = options["positional"]
            assert isinstance(positional, list)
            if len(positional) != 1:
                raise CliError("Usage: xenq injection authorize <http://127.0.0.1:PORT>")
            entry = guard.authorize(str(positional[0]))
            print(f"Authorization recorded for {entry['origin']}")
            print("Scope: loopback-only. This does not authorize remote targets or destructive testing.")
            return 0
        if action == "report":
            options = _parse_injection_options(extra)
            name = str(options["name"] or "xenq-injection-report")
            paths = guard.generate_report(name)
            print("XENQ INJECTION GUARD reports:")
            for report_format, path in paths.items():
                print(f"  {report_format.upper()}: {path}")
            print("Statuses distinguish detected, suspected, verified, and remediated findings.")
            return 0
        if action == "verify":
            options = _parse_injection_options(extra)
            positional = options["positional"]
            assert isinstance(positional, list)
            if len(positional) != 1:
                raise CliError("Usage: xenq injection verify <FINDING-ID> [--source PATH]")
            source = options["source"]
            finding = guard.verify(str(positional[0]), Path(str(source)) if source else None)
            print(f"Finding {finding.id}: {finding.status}")
            print(f"Location: {finding.location}" + (f" line {finding.line}" if finding.line else ""))
            return 0

        category = action if action in CATEGORIES else None
        if action == "scan":
            category = None
        elif category is None:
            raise CliError("Unknown injection command. Run `xenq injection help`.")

        options = _parse_injection_options(extra)
        source = options["source"]
        target = options["target"]
        positional = options["positional"]
        assert isinstance(positional, list)
        if target is None and positional:
            candidate = str(positional[0])
            markdown_link = re.search(r"https?://[^\s\]]+", candidate)
            candidate_url = markdown_link.group(0) if markdown_link else candidate
            if candidate_url.startswith("http://") or candidate_url.startswith("https://"):
                target = candidate_url
            elif source is None:
                source = candidate
        categories = CATEGORIES if category is None else (category,)
        findings = []
        if target:
            if not target.startswith(("http://127.0.0.1", "http://localhost", "https://localhost", "http://[::1]", "https://[::1]")):
                raise PermissionError("Remote and public target scanning is refused. Authorize a loopback training URL or use --source for source review.")
            active = bool(options["active"])
            if active and not bool(options["confirm_active"]):
                if not _injection_confirm_active():
                    raise CliError("Active testing cancelled; no active requests were sent.")
                confirmed = True
            else:
                confirmed = bool(options["confirm_active"])
            findings = guard.scan_target(str(target), categories, active=active, confirm_active=confirmed)
        else:
            if source is None:
                source = "."
            print("XENQ INJECTION GUARD - authorized defensive assessment")
            print("Non-destructive source analysis is enabled. Active HTTP checks require explicit loopback authorization.")
            findings = guard.scan_source(str(source), categories)

        _print_injection_findings(findings)
        paths = guard.generate_report("xenq-injection-report")
        print("Reports:")
        for report_format, path in paths.items():
            print(f"  {report_format.upper()}: {path}")
        return 1 if any(getattr(finding, "severity") in {"high", "critical"} for finding in findings) else 0
    except PermissionError as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2
    except (CliError, ValueError, OSError) as error:
        print(f"xenq: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
