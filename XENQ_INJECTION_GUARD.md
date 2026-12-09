# XENQ INJECTION GUARD

XENQ INJECTION GUARD is a defensive, source-and-loopback assessment module for applications you own or are explicitly authorized to test. It does not execute operating-system commands, extract databases, collect private data, exploit findings, or perform destructive testing.

## Safety boundary

- Source scanning may inspect a supplied file or directory.
- Discovery and active checks are restricted to `127.0.0.1`, `localhost`, or `::1` targets.
- Remote targets are rejected for active testing.
- A loopback origin must be explicitly authorized before target crawling or active checks.
- Active mode requires both `--active` and `--confirm-active`, or an interactive `AUTHORIZED` confirmation.
- Source paths are treated as data. Only small text files are read.
- Reports contain redacted evidence and do not collect database rows or private application responses.
- Active checks send only fixed harmless reflection canaries; they do not attempt payload chaining or destructive actions.

## Commands

At the Termux shell prompt:

```sh
xenq injection
xenq injection help
xenq injection scan --source ./app
xenq injection sql --source ./app
xenq injection xss --source ./app
xenq injection command --source ./app
xenq injection nosql --source ./app
xenq injection ldap --source ./app
xenq injection xml --source ./app
xenq injection ssti --source ./app
xenq injection path --source ./app
xenq injection header --source ./app
xenq injection ssrf --source ./app
xenq injection authorize http://127.0.0.1:8000
xenq injection scan --target http://127.0.0.1:8000
xenq injection xss --target http://127.0.0.1:8000 --active --confirm-active
xenq injection report --name weekly-review
xenq injection verify XIG-1234567890AB --source ./app
```

Category alternatives:

- `sql`
- `xss`
- `command`
- `nosql`
- `ldap`
- `xml`
- `ssti`
- `path`
- `header`
- `ssrf`

## Authorization

Before target crawling or active checks, authorize the exact loopback origin:

```sh
xenq injection authorize http://127.0.0.1:8000
```

Authorization is stored in `~/.config/xenq/injection-authorized.json`. It records only origin, authorized status, and loopback scope. Add or remove authorization only with your own trust and ownership of the training app.

## Passive discovery and source checks

```sh
xenq injection scan --source ./app
```

This checks source text and static HTML inputs. Findings are classified as:

- **detected** — source pattern or direct unsafe construct was found.
- **suspected** — evidence is incomplete and manual confirmation is required.
- **verified** — the issue or a harmless active canary was observed, or source verification found it still present.
- **remediated** — source verification found the specific pattern absent.

Discovery does not mark reflection as SQL injection. SQL findings raised only from source or parameterized-query review may be `suspected/detected` rather than verified.

## Active loopback checks

Discovery never sends canary payloads:

```sh
xenq injection scan --target http://127.0.0.1:8000
```

Active checks require explicit authorization and confirmation:

```sh
xenq injection xss --target http://127.0.0.1:8000 --active --confirm-active
```

The active test substitutes a fixed canary in discovered query parameters only. It does not submit destructive SQL, run shell commands, read files, request external URLs, or create persistent state.

## Reports

Every completed scan writes three reports under `~/.config/xenq/injection-reports/`:

- `.json` — structured findings, input points, counts, and statuses.
- `.txt` — plain terminal-readable evidence and remediation.
- `.html` — a local defensive report table.

A custom report name:

```sh
xenq injection report --name auth-review
```

Generated files are `auth-review.json`, `auth-review.txt`, and `auth-review.html`.

## Verification

After applying a fix:

```sh
xenq injection verify XIG-1234567890AB --source ./app
```

Verification is source-specific. It searches the finding category’s unsafe patterns. If the pattern is absent, the finding is remediated; if it is still present, it remains verified. A successful source check does not prove every runtime condition is safe—manual retesting is also required.

## Finding severities and confidence

- Severity: informational, low, medium, high, critical.
- Confidence: low, medium, high.
- Status: detected, suspected, verified, remediated.

## Prevention engine

### SQL injection

Use bound parameters and prepared statements:

```python
cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
```

Do not build SQL with `+`, `.format`, f-strings, or `%` interpolation.

### XSS

Use text nodes/context-aware encoding:

```javascript
element.textContent = untrustedValue
```

Avoid `innerHTML` and React `dangerouslySetInnerHTML`. Add a restrictive CSP and encode for HTML, attribute, JavaScript, URL, and CSS contexts separately.

### Command injection

Avoid shells:

```python
subprocess.run(["trusted-binary", "--value", validated_value], shell=False, check=True)
```

Never pass `shell=True` with dynamic input.

### NoSQL injection

Validate JSON types and reject reserved operators:

```python
if not isinstance(user_id, str):
    raise ValueError("invalid user id")
collection.find_one({"_id": user_id})
```

Never pass request objects directly as database operators.

### LDAP injection

Escape LDAP filter values and avoid concatenating request input.

### XML/XXE

Disable DTDs and external entities:

```python
import defusedxml.ElementTree as ET
root = ET.fromstring(untrusted_xml)
```

Or configure the selected parser explicitly and reject DTD declarations.

### SSTI

Do not compile request text as a template. Pass request values as variables and use sandboxed templates.

### Path traversal

Resolve and verify the requested path under an approved base directory:

```python
base = Path("/safe/files").resolve()
requested = (base / filename).resolve()
if base not in requested.parents:
    raise ValueError("path outside allowed directory")
```

Use allowlisted names and do not trust caller-provided absolute paths.

### HTTP header injection

Reject CR/LF/control characters and validate redirect destinations. Do not copy request values into response headers.

### SSRF

Resolve destination URLs, reject private/link-local/loopback ranges unless explicitly allowed, validate DNS repeatedly, and block redirects or revalidate every hop. Use least privilege and no metadata credentials.

## Unavailable features

- No remote active testing or public scanning.
- No database dumps or private-data collection.
- No exploit automation or destructive payloads.
- No stealth/persistence behavior.
- No false “verified” claim for source findings that only match an insecure pattern; source findings begin detected/suspected and require explicit verification.
