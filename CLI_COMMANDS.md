# XENQ CLI Commands

The commands below are implemented by `xenq_cli`. Examples assume XENQ is installed with `bash install.sh` inside Termux.

| Command | Behavior | Success/error status |
|---|---|---|
| `xenq` | Starts the interactive XENQ prompt. | `0` on normal exit. |
| `xenq --version` | Prints the runtime version. | `0`. |
| `xenq help` | Lists available commands and REPL built-ins. | `0`. |
| `xenq run hello.xq` | Reads UTF-8 `.xq`, executes supported declarations/output, reports diagnostics, and previews WEB+PAINT if present. | `0` success, `1` source errors, `2` file/usage errors. |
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
- `check <file.xq>` — syntax-check a source file.
- `studio` — open the configured Studio URL.
- `exit` / `quit` — leave the REPL.

The REPL evaluates XENQ statements only; it does not dispatch shell commands. Each input line is parsed as one statement. The runtime keeps history for the current session; persistent history storage is not currently configured.

## Project safety

Project names are limited to letters, digits, hyphens, and underscores, start with a letter or digit, and cannot overwrite existing files/directories. File execution requires `.xq`, reads UTF-8 in place, and does not modify the source. Website preview output is placed beneath `.xenq/site/<source-name>/index.html`; existing source files are left untouched.
