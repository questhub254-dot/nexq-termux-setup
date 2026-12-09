# XENQ CLI Commands

The commands below are implemented by `xenq_cli`. Examples assume XENQ is installed with `bash install.sh` inside Termux.

| Command | Behavior | Success/error status |
|---|---|---|
| `xenq` | Starts the interactive XENQ prompt. | `0` on normal exit. |
| `xenq --version` | Prints the runtime version. | `0`. |
| `xenq help` | Lists available commands and REPL built-ins. | `0`. |
| `xenq run hello.xq` | Reads UTF-8 `.xq`, executes supported declarations/output, reports diagnostics, and writes a WEB+PAINT preview when present. | `0` success, `1` source errors, `2` file/usage errors. |
| `xenq run hello.xq --serve [--port 8000]` | Generates the WEB preview and serves it at `http://127.0.0.1:PORT/` until Ctrl+C. Port `0` picks an available port. | `0` after stopping, `1` source errors, `2` file/server errors. |
| `xenq serve [main.xq] [--port 8000]` | Runs the WEB source and starts the loopback server. This command blocks while the site is running. | Same as `run --serve`. |
| `xenq check hello.xq` | Parses and validates without printing program output or writing a preview. | `0` clean, `1` source errors, `2` file/usage errors. |
| `xenq new hello` | Creates `hello/main.xq`, `README.md`, and `xenq.config`; refuses existing paths. | `0` success, `2` invalid name or filesystem failure. |
| `xenq new hello --website` | Creates the same structure with WEB/PAINT example source. | As above. |
| `xenq init` | Creates project files in the current directory; refuses if any destination exists. | `0` success, `2` conflict/filesystem failure. |
| `xenq init --website` | Initializes current directory with the WEB/PAINT example. | As above. |
| `xenq studio` | Opens the configured Studio URL, if available. | `0` opened, `1` unconfigured/opener unavailable, `2` invalid URL. |
| `xenq config studio-url <url>` | Saves an `http://` or `https://` Studio URL under the user's XDG config directory. | `0` success, `2` invalid input/filesystem failure. |
| `xenq update` | Reports no verified release source is configured; does not make a network request or pretend to update. | `1`, because no update was attempted. |
| `xenq uninstall` | Requests confirmation, then removes only the verified Termux runtime and launcher. | `0` success/cancel, `2` safety/filesystem error. |

## Interactive commands

- `help` — show REPL help.
- `clear` / `cls` — clear the terminal display.
- `history` — print input entered during this session.
- `reset` — clear variables and input history for the current XENQ session.
- `run <file.xq>` — execute a source file.
- `run <file.xq> --serve` — run and serve a WEB project on localhost.
- `serve [file.xq]` — run the current/default source and start its local website.
- `check <file.xq>` — syntax-check a source file.
- `studio` — open the configured Studio URL.
- `exit` / `quit` — leave the REPL.

The REPL evaluates XENQ statements only; it does not dispatch shell commands. Each input line is parsed as one statement. The runtime keeps history for the current session; persistent history storage is not currently configured. Within the REPL, `serve [file.xq] [--port PORT]` starts the local site and occupies the prompt until stopped with Ctrl+C.

## Multi-page WEB syntax (Termux runtime)

```xenq
web page home "Home"
web page profile "Profile"
web container nav in home
web link to_profile "PROFILE" to profile in nav
web heading welcome "Welcome" in home
web heading profile_title "Your profile" in profile
```

`web page id "Title"` creates a route; the first declared page is `/`, and later IDs map to `/<id>/`. `web link id "Label" to page-id [in container-id]` renders a normal clickable internal link. The server and generated nested preview files serve each page separately. The React browser Studio still uses its older single-page preview grammar. Links provide navigation only: authentication, form submission, and saving data are not implemented.

## Project safety

Project names are limited to letters, digits, hyphens, and underscores, start with a letter or digit, and cannot overwrite existing files/directories. File execution requires `.xq`, reads UTF-8 in place, and does not modify the source. Website preview output is placed beneath `.xenq/site/<source-name>/index.html`; existing source files are left untouched.

## XENQ INJECTION GUARD

```sh
xenq injection help
xenq injection authorize http://127.0.0.1:8000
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
xenq injection scan --target http://127.0.0.1:8000
xenq injection xss --target http://127.0.0.1:8000 --active --confirm-active
xenq injection report --name weekly-review
xenq injection verify XIG-1234567890AB --source ./app
```

Active checks are allowed only for authorized loopback targets and require confirmation. Source checks are defensive and do not execute application code or operating-system commands.
