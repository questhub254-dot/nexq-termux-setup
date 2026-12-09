"""XENQ INJECTION GUARD: defensive, non-destructive injection assessment.

This module does not execute shell commands or exploit targets. Active checks use
only loopback targets and harmless reflection/canary requests after authorization.
"""

from __future__ import annotations

import json
import re
import html
import urllib.parse
import urllib.request
import urllib.error
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

CATEGORIES = ("sql", "xss", "command", "nosql", "ldap", "xml", "ssti", "path", "header", "ssrf")
CATEGORY_NAMES = {
    "sql": "SQL injection", "xss": "Cross-site scripting", "command": "Command injection",
    "nosql": "NoSQL injection", "ldap": "LDAP injection", "xml": "XML injection/XXE",
    "ssti": "Server-side template injection", "path": "Path traversal",
    "header": "HTTP header injection", "ssrf": "Server-side request forgery",
}
SEVERITY_RANK = {"informational": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass
class Finding:
    id: str
    category: str
    title: str
    severity: str
    confidence: str
    status: str
    location: str
    line: int | None
    evidence: str
    cause: str
    remediation: str


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.inputs: list[dict[str, str]] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag in {"input", "textarea", "select"}:
            name = values.get("name")
            if name:
                self.inputs.append({"name": name, "tag": tag, "type": values.get("type", "text")})
        elif tag == "form":
            self.inputs.append({"form_action": values.get("action", ""), "tag": "form"})
        elif tag == "a" and values.get("href"):
            self.links.append(values["href"] or "")


class InjectionGuard:
    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or Path.home() / ".config" / "xenq"
        self.authorization_file = self.config_dir / "injection-authorized.json"
        self.findings_file = self.config_dir / "injection-findings.json"
        self.report_dir = self.config_dir / "injection-reports"
        try:
            self.report_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise PermissionError(f"Cannot create XENQ INJECTION GUARD config/report directory: {error}") from error
        if self.config_dir.is_symlink() or self.authorization_file.is_symlink() or self.findings_file.is_symlink():
            raise PermissionError("Refusing to use XENQ INJECTION GUARD through a symlinked config path.")
        self.findings: list[Finding] = []
        self.input_points: list[dict[str, str]] = []
        self._load_findings()

    def _load_findings(self) -> None:
        try:
            data = json.loads(self.findings_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return
        if not isinstance(data, list):
            return
        for item in data:
            if not isinstance(item, dict):
                continue
            try:
                required = Finding.__dataclass_fields__.keys()
                self.findings.append(Finding(**{key: item[key] for key in required if key in item}))
            except (KeyError, TypeError):
                continue

    def authorize(self, target: str) -> dict[str, object]:
        normalized = self._normalize_target(target)
        if not normalized:
            raise ValueError("Authorization target must be a valid http:// or https:// URL.")
        origin = urllib.parse.urlsplit(normalized)
        if origin.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Only explicitly listed private/loopback targets are accepted for this guard. Use source scanning for remote code review.")
        entries = self._authorization_entries()
        for item in entries:
            if item.get("origin") == f"{origin.scheme}://{origin.netloc.lower()}":
                return item
        entry = {
            "origin": f"{origin.scheme}://{origin.netloc.lower()}",
            "authorized": True,
            "scope": "loopback-only",
        }
        entries.append(entry)
        self._write_authorization(entries)
        return entry

    def is_authorized(self, target: str) -> bool:
        normalized = self._normalize_target(target)
        if not normalized:
            return False
        origin = urllib.parse.urlsplit(normalized)
        origin_name = f"{origin.scheme}://{origin.netloc.lower()}"
        return any(item.get("origin") == origin_name and item.get("authorized") is True for item in self._authorization_entries())

    def scan_source(self, source: Path | str, categories: Iterable[str] | None = None) -> list[Finding]:
        root = Path(source).expanduser().resolve()
        selected = set(categories or CATEGORIES)
        if root.is_file():
            files = [root]
        elif root.is_dir():
            files = sorted(path for path in root.rglob("*") if path.is_file() and not any(part in {".git", "node_modules", "dist", "__pycache__", ".venv", "venv"} for part in path.parts) and path.stat().st_size <= 1_000_000)
        else:
            raise ValueError(f"Source path not found: {root}")
        for path in files:
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            relative = str(path)
            try:
                relative = str(path.relative_to(root.parent if root.is_file() else root))
            except ValueError:
                pass
            self._scan_source_text(relative, text, selected)
        result = self._deduplicate()
        self._persist_findings()
        return result

    def scan_target(self, target: str, categories: Iterable[str] | None = None,
                    active: bool = False, confirm_active: bool = False,
                    max_pages: int = 20) -> list[Finding]:
        url = self._normalize_target(target)
        if not url:
            raise ValueError("Target must be a valid http:// or https:// URL.")
        parsed = urllib.parse.urlsplit(url)
        if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Active/local discovery refused for non-loopback hosts. Add a loopback training target and authorize it explicitly.")
        if not self.is_authorized(url):
            raise PermissionError("Target is not explicitly authorized. Run `xenq injection authorize <target>` first.")
        if active and not confirm_active:
            raise PermissionError("Active testing requires --confirm-active and explicit authorization.")

        base_origin = f"{parsed.scheme}://{parsed.netloc}"
        queue = [url]
        seen: set[str] = set()
        while queue and len(seen) < max_pages:
            current = queue.pop(0)
            if current in seen:
                continue
            seen.add(current)
            parsed_current = urllib.parse.urlsplit(current)
            if f"{parsed_current.scheme}://{parsed_current.netloc}" != base_origin:
                continue
            try:
                request = urllib.request.Request(current, headers={"User-Agent": "XENQ-Injection-Guard/1.0", "Accept": "text/html"})
                with urllib.request.urlopen(request, timeout=5) as response:
                    content_type = response.headers.get("Content-Type", "")
                    body = response.read(1_000_000)
                if "text/html" not in content_type.lower():
                    continue
                text = body.decode("utf-8", errors="replace")
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
                continue

            parser = _FormParser()
            try:
                parser.feed(text)
            except Exception:
                continue
            parsed_page = urllib.parse.urlsplit(current)
            parameters = urllib.parse.parse_qs(parsed_page.query, keep_blank_values=True)
            for name in parameters:
                point = {"type": "query", "name": name, "target": current.split("?")[0], "page": current}
                self.input_points.append(point)
                if active:
                    self._active_reflection_check(current, name, set(categories or CATEGORIES))
            for link in parser.links:
                absolute = urllib.parse.urljoin(current, link)
                if urllib.parse.urlsplit(absolute).netloc == parsed.netloc:
                    queue.append(absolute)
            for item in parser.inputs:
                name = item.get("name")
                if name:
                    point = {"type": item.get("tag", "input"), "name": name, "target": current, "page": current}
                    self.input_points.append(point)
                    if active:
                        self._active_reflection_check(current, name, set(categories or CATEGORIES))

        if not seen:
            self._deduplicate_input_points()
            result = self._deduplicate()
            self._persist_findings()
            return result
        self._deduplicate_input_points()
        result = self._deduplicate()
        self._persist_findings()
        return result

    def verify(self, finding_id: str, source: Path | str | None = None) -> Finding:
        finding = next((item for item in self.findings if item.id == finding_id), None)
        if finding is None:
            raise ValueError("Unknown finding ID.")
        if source:
            root = Path(source).expanduser().resolve()
            if root.is_file():
                files = [root]
            elif root.is_dir():
                files = [path for path in root.rglob("*") if path.is_file() and path.stat().st_size <= 1_000_000]
            else:
                raise ValueError("Verification source path not found.")
            needles = {
                "sql": (r"execute\s*\(.*\+", r"cursor\.execute\s*\(.*%s"),
                "xss": (r"innerHTML\s*=", r"dangerouslySetInnerHTML"),
                "command": (r"os\.system\s*\(", r"shell\s*=\s*True"),
                "nosql": (r"\$where", r"\.eval\s*\("),
                "ldap": (r"ldap.*filter.*\+", r"\(&.*\+"),
                "xml": (r"xml\.etree\.ElementTree\.(?:fromstring|parse)", r"lxml\.etree\.(?:fromstring|parse)"),
                "ssti": (r"render_template_string\s*\(", r"Template\s*\(.*request"),
                "path": (r"open\s*\([^\n]*\.\.", r"send_file\s*\([^\n]*request"),
                "header": (r"response\.headers.*request", r"set_header.*request"),
                "ssrf": (r"(?:requests|urllib).*get\s*\([^\n]*request", r"urlopen\s*\([^\n]*request"),
            }.get(finding.category, ())
            found = False
            for path in files:
                try:
                    text = path.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                if any(re.search(pattern, text, re.IGNORECASE) for pattern in needles):
                    found = True
                    break
            finding.status = "verified" if found else "remediated"
        else:
            if finding.status not in {"verified", "remediated"}:
                finding.status = "suspected"
        self._persist_findings()
        return finding

    def generate_report(self, base_name: str = "xenq-injection-report") -> dict[str, Path]:
        self.report_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", base_name).strip("-") or "xenq-injection-report"
        json_path = self.report_dir / f"{safe_name}.json"
        txt_path = self.report_dir / f"{safe_name}.txt"
        html_path = self.report_dir / f"{safe_name}.html"

        payload = {
            "module": "XENQ INJECTION GUARD",
            "findings": [asdict(item) for item in self.findings],
            "input_points": self.input_points,
            "counts": self.summary_counts(),
            "disclaimer": "Authorized, defensive assessment only. No private data, database extraction, destructive testing, or arbitrary exploitation.",
        }
        json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

        lines = ["XENQ INJECTION GUARD REPORT", "=" * 28, ""]
        counts = payload["counts"]
        lines.append("Counts: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
        lines.append("Input points: " + str(len(self.input_points)))
        lines.append("")
        for finding in sorted(self.findings, key=lambda item: (SEVERITY_RANK.get(item.severity, 0), item.category), reverse=True):
            lines.extend([
                f"[{finding.severity.upper()}] {finding.id} - {finding.title}",
                f"Category: {CATEGORY_NAMES.get(finding.category, finding.category)}",
                f"Confidence: {finding.confidence}  Status: {finding.status}",
                f"Location: {finding.location}" + (f" line {finding.line}" if finding.line else ""),
                f"Evidence: {finding.evidence}",
                f"Cause: {finding.cause}",
                f"Remediation: {finding.remediation}",
                "",
            ])
        if not self.findings:
            lines.append("No findings recorded.")
        txt_path.write_text("\n".join(lines), encoding="utf-8")

        rows = []
        for finding in sorted(self.findings, key=lambda item: SEVERITY_RANK.get(item.severity, 0), reverse=True):
            rows.append(f"<tr><td><code>{html.escape(finding.id)}</code></td><td>{html.escape(finding.category)}</td><td>{html.escape(finding.severity)}</td><td>{html.escape(finding.confidence)}</td><td>{html.escape(finding.status)}</td><td>{html.escape(finding.location)}</td><td>{html.escape(finding.cause)}</td><td>{html.escape(finding.remediation)}</td></tr>")
        html_path.write_text("""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>XENQ INJECTION GUARD</title>
<style>body{font-family:system-ui;margin:2rem;background:#081014;color:#d9edf0}table{border-collapse:collapse;width:100%}th,td{border:1px solid #27434a;padding:.6rem;text-align:left}th{background:#10252b}code{color:#55f6df}</style></head>
<body><h1>XENQ INJECTION GUARD</h1><p>Authorized, defensive assessment. No private-data collection or destructive exploitation.</p><table><thead><tr><th>ID</th><th>Category</th><th>Severity</th><th>Confidence</th><th>Status</th><th>Location</th><th>Cause</th><th>Remediation</th></tr></thead><tbody>""" + "".join(rows) + "</tbody></table></body></html>", encoding="utf-8")
        return {"json": json_path, "txt": txt_path, "html": html_path}

    def summary_counts(self) -> dict[str, int]:
        counts = {status: 0 for status in ("detected", "suspected", "verified", "remediated")}
        for finding in self.findings:
            counts[finding.status] = counts.get(finding.status, 0) + 1
        counts["all"] = len(self.findings)
        return counts

    def _authorization_entries(self) -> list[dict[str, object]]:
        try:
            data = json.loads(self.authorization_file.read_text(encoding="utf-8"))
            return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return []

    def _write_authorization(self, entries: list[dict[str, object]]) -> None:
        self.authorization_file.parent.mkdir(parents=True, exist_ok=True)
        if self.authorization_file.parent.is_symlink() or self.authorization_file.is_symlink():
            raise ValueError("Refusing to write authorization through a symlink.")
        self.authorization_file.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")

    def _normalize_target(self, target: str) -> str:
        value = target.strip()
        if any(character.isspace() or ord(character) < 32 for character in value) or "\\" in value:
            return ""
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            return ""
        try:
            parsed.port
        except ValueError:
            return ""
        return value

    def _add(self, category: str, title: str, severity: str, confidence: str, status: str,
             location: str, line: int | None, evidence: str, cause: str, remediation: str) -> None:
        fingerprint = f"{category}|{location}|{line}|{title}|{evidence[:80]}"
        finding_id = "XIG-" + __import__("hashlib").sha256(fingerprint.encode()).hexdigest()[:12].upper()
        if any(item.id == finding_id for item in self.findings):
            return
        self.findings.append(Finding(finding_id, category, title, severity, confidence, status,
                                     location, line, evidence[:500], cause, remediation))

    def _deduplicate(self) -> list[Finding]:
        unique: dict[str, Finding] = {item.id: item for item in self.findings}
        self.findings = list(unique.values())
        return self.findings

    def _deduplicate_input_points(self) -> list[dict[str, str]]:
        unique: dict[str, dict[str, str]] = {}
        for point in self.input_points:
            unique[f"{point.get('type')}|{point.get('name')}|{point.get('target')}"] = point
        self.input_points = list(unique.values())
        return self.input_points

    def _active_reflection_check(self, page: str, name: str, categories: set[str]) -> None:
        canary = "XENQ_INJECTION_GUARD_7f31"
        parsed = urllib.parse.urlsplit(page)
        params = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        params[name] = [canary]
        query = urllib.parse.urlencode(params, doseq=True)
        url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, query, ""))
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "XENQ-Injection-Guard/1.0", "Accept": "text/html"})
            with urllib.request.urlopen(request, timeout=5) as response:
                body = response.read(1_000_000).decode("utf-8", errors="replace")
            if canary in body:
                if "xss" in categories:
                    self._add("xss", "Input canary reflected in the response", "medium", "high", "verified",
                              url.split("?")[0], None, f"Harmless canary '{canary}' appeared in HTML or text.",
                              "The input was accepted and returned without demonstrated contextual encoding.",
                              "HTML-encode untrusted output according to its exact context and add a CSP.")
                if "sql" in categories:
                    self._add("sql", "Input parameter reflected by the application", "low", "low", "suspected",
                              url.split("?")[0], None, f"Harmless canary '{canary}' was reflected.",
                              "Reflection alone does not prove SQL injection; parameterized query review is required.",
                              "Use parameterized statements and test with a controlled training database.")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
            return

    def _scan_source_text(self, location: str, text: str, categories: set[str]) -> None:
        lines = text.splitlines()
        patterns = {
            "sql": [
                (r"(?:execute|executemany)\s*\([^\n]*(?:\+|%|\.format\s*\()", "String-built SQL query", "high", "high",
                 "The SQL statement is assembled with dynamic input or string formatting.",
                 "Use bound parameters/prepared statements and never interpolate user input into SQL."),
            ],
            "xss": [
                (r"(?:innerHTML\s*=|dangerouslySetInnerHTML)", "Unsafe dynamic HTML rendering", "high", "high",
                 "Untrusted output is assigned to innerHTML or React's dangerouslySetInnerHTML.",
                 "Use textContent/framework escaping, context-aware encoding, and a strict CSP."),
            ],
            "command": [
                (r"(?:os\.system\s*\(|subprocess\.(?:run|Popen|call)\s*\([^\n]*shell\s*=\s*True)", "Shell command construction", "critical", "high",
                 "An application may invoke a shell or pass dynamic input to an operating-system command.",
                 "Avoid shells; use subprocess argument arrays and strict allowlists, or remove shell execution."),
            ],
            "nosql": [
                (r"(?:\$where|\$ne|\.eval\s*\(|\bwhere\s*=)", "Unsafe NoSQL/operator construction", "high", "medium",
                 "Dynamic NoSQL operators or JavaScript evaluation may expose user-controlled query logic.",
                 "Validate types/keys, reject MongoDB operators, and use an ORM/query builder with server-side validation."),
            ],
            "ldap": [
                (r"(?:ldap3?|LDAP)_[^\n]*\+|filter\s*=\s*[^\n]*(?:request|input)", "Dynamic LDAP filter construction", "high", "medium",
                 "A directory filter appears to interpolate untrusted input.",
                 "Escape LDAP filter values and use a dedicated library/filter builder."),
            ],
            "xml": [
                (r"(?:xml\.etree\.ElementTree\.(?:fromstring|parse)|lxml\.etree\.(?:fromstring|parse)|DocumentBuilderFactory)", "Potentially unsafe XML parser", "high", "medium",
                 "An XML parser may accept external entities or DTDs without an obvious secure configuration.",
                 "Disable DTDs and external entities, reject undeclared features, and use a hardened XML library."),
            ],
            "ssti": [
                (r"(?:render_template_string|Template\s*\([^\n]*request|jinja2\.Template\s*\([^\n]*input)", "Server-side template rendering risk", "high", "medium",
                 "User-controlled text may be passed to a server-side template engine.",
                 "Never compile request text as a template; pass data as variables and use sandboxed templates."),
            ],
            "path": [
                (r"(?:open\s*\([^\n]*(?:request|input|path)|send_file\s*\([^\n]*(?:request|input)|\.join\([^\n]*(?:request|input))", "Potential path traversal", "high", "high",
                 "A file path appears to be derived from dynamic input.",
                 "Use allowlisted filenames, resolve and normalize paths, and enforce a base-directory boundary."),
            ],
            "header": [
                (r"(?:response\.headers|set_header|setHeader)[^\n]*(?:request|input|Location)", "Potential HTTP header injection", "high", "medium",
                 "Dynamic data may be written into a response header or redirect location.",
                 "Reject CR/LF and control characters; use fixed enum values or URL builders and validate redirects."),
            ],
            "ssrf": [
                (r"(?:requests\.(?:get|post)\s*\([^\n]*(?:request|input|url)|urllib\.request\.urlopen\s*\([^\n]*(?:request|input)|fetch\s*\([^\n]*(?:request|input))", "Potential SSRF", "high", "medium",
                 "A server-side HTTP request appears to receive a dynamic URL.",
                 "Resolve and allowlist destinations, block private/link-local IP ranges, and disable redirects or revalidate each hop."),
            ],
        }
        for category in categories:
            for pattern, title, severity, confidence, cause, remediation in patterns.get(category, []):
                for number, line in enumerate(lines, start=1):
                    if re.search(pattern, line, re.IGNORECASE):
                        redacted = re.sub(r"(?i)(password|token|secret|api[_-]?key)\s*[=:]\s*[^\s]+", r"\1=<redacted>", line.strip())
                        self._add(category, title, severity, confidence, "detected", location, number,
                                  redacted[:300], cause, remediation)

    def _persist_findings(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        if self.findings_file.is_symlink():
            raise PermissionError("Refusing to persist findings through a symlink.")
        self.findings_file.write_text(
            json.dumps([asdict(item) for item in self.findings], indent=2) + "\n",
            encoding="utf-8",
        )
