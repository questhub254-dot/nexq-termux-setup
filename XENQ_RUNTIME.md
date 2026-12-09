# XENQ Runtime

## Architecture

The Termux runtime is a dependency-free Python implementation of a deliberately bounded XENQ subset. Python is the implementation language only; user source remains XENQ.

- `xenq_cli/lexer.py` tokenizes quoted strings, escaped characters, comments, and `:` with source columns.
- `xenq_cli/parser.py` parses supported XENQ statements and produces line-numbered diagnostics.
- `xenq_cli/model.py` stores parsed statements and diagnostics.
- `xenq_cli/runtime.py` evaluates declaration values and `zha` output; it performs no `eval`, shell execution, or arbitrary code execution.
- `xenq_cli/paint.py` validates PAINT command arguments and compiles only allowed CSS properties/values.
- `xenq_cli/web.py` emits an escaped, script-free HTML preview for supported WEB nodes.
- `xenq_cli/server.py` serves the generated preview over a loopback-only HTTP server.
- `xenq_cli/cli.py` implements the REPL, commands, files, project generation, localhost server, Studio URL, and safe uninstall.
- `install.sh` installs the standard-library runtime and a launcher under `$PREFIX`.

The CLI is separate from the React/Supabase Studio app. It has no Supabase client, service key, npm requirement, or local server dependency.

## Supported language

### Declarations

```xenq
qen name : Text @VEX "XENQ"
qen count : Int @VEX 3
qen ratio : Float @VEX 0.75
qen enabled : Bool @VEX true
```

`thar` is accepted as the existing declaration synonym. Text must be quoted; numeric and boolean values are validated.

### Output

```xenq
zha @ITH "Hello from XENQ!" @ORU
qen name : Text @VEX "XENQ"
zha @ITH "Hello from " name "!" @ORU
```

Quoted fragments and declared values are concatenated. Bare tokens not matching a variable are printed literally for compatibility with the current browser interpreter.

### XENQ WEB: real local page routes

```xenq
web page home "XENQ Website"
web page about "About XENQ"
web container home_nav in home
web link home_to_about "ABOUT" to about in home_nav
web heading brand "XENQ STUDIO" in home
web paragraph tagline "Create beyond limits." in home
web heading about_title "About" in about
web link about_to_home "HOME" to home in about
```

`web page id "Title"` declares an actual route. The first declared page is `/`; subsequent page IDs map to `/<id>/`. `web link id "Label" to page-id [in container-id]` emits an ordinary internal anchor. The localhost server and generated nested preview files both handle these links. `web page "Title"` remains supported as the legacy single-page form.

Supported content elements are `container`, `heading`, `paragraph`, `link`, and display-only `button`. Elements may be placed inside page IDs or containers using `in parent-id`; declarations without a parent belong to the most recently declared page. IDs are unique. Containers may contain elements; page IDs are route roots. Nesting limit: 12. Node limit: 300. Buttons still have no event handlers or actions.

### XENQ PAINT

The CLI uses the XENQ command vocabulary and compiler rules: `rang`, `back`, `size`, `font`, `align`, `space`, `glow`, `bord`, `width`, `height`, `round`, `opacity`, `shadow`, `display`, and `position`. Unknown targets, unsupported values, and invalid numbers generate PAINT diagnostics. Repeated valid properties replace earlier styles and warn. Browser rendering is static and contains no script.

Run `xenq serve main.xq` or `xenq run main.xq --serve` to serve the generated site over HTTP at `127.0.0.1`. Add `--port 8080` to choose another port, or use `--port 0` to have the OS select a free port. The loopback server serves only generated route files; it is not exposed to other devices and stops with Ctrl+C.

Supported values and limits match [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md). This runtime implements routes and internal links, but not gradients, forms, images, event handlers, animations, responsive breakpoints, input fields, or real website authentication/data. It does not claim unsupported syntax works.

## Limits and safety

- Source limit: 250,000 characters and 5,000 lines.
- Output limit: 1,000 lines.
- WEB limit: 300 nodes; 12 nested container levels.
- File execution is read-only and requires `.xq` UTF-8 files.
- User text is HTML-escaped. Generated CSS values come from a strict whitelist.
- The preview CSP disallows scripts and network connections; generated HTML uses no external fonts or JavaScript.
- WEB preview output is written beneath the current project's `.xenq/site/` directory, not the install tree.
- Project creation refuses existing names and is staged before the final directory rename.

## Testing

From the repository root with Python 3.10+:

```sh
python -m unittest discover -s tests -p 'test_xenq_cli.py' -v
```

The tests exercise the language subset, diagnostics, output, WEB/PAINT render safety, command behavior, project creation, and working-directory independence. No third-party Python packages are needed.
