# XENQ Termux Command Sheet

Use this as the copy-and-paste reference for the XENQ Termux CLI. It distinguishes commands for Termux's normal shell (`$`) from statements entered inside XENQ (`XENQ >`).

## 1. Install or update XENQ

Run these at Termux's normal `$` prompt:

```sh
pkg update
pkg install git
cd ~
git clone https://github.com/questhub254-dot/nexq-termux-setup.git
cd nexq-termux-setup
bash install.sh
```

Already cloned? Update/reinstall the CLI with:

```sh
cd ~/nexq-termux-setup
git pull --ff-only
bash install.sh
```

The `xenq` command is installed globally under Termux's `$PREFIX/bin`; it should work from any folder and after reopening Termux.

## 2. Create and run a regular XENQ project

All commands in this section are entered at the `$` prompt:

```sh
cd ~
xenq new my-project
cd my-project
xenq check main.xq
xenq run main.xq
```

`xenq new` creates `main.xq`, `README.md`, and `xenq.config`. It refuses to overwrite an existing project. To edit the source on-device, use Nano:

```sh
nano main.xq
```

Save with **Ctrl+O**, **Enter**, then exit with **Ctrl+X**. If Nano is not installed, run `pkg install nano` first.

## 3. Create and run a XENQ WEB website locally

Create a WEB/PAINT starter project, edit its source, check it, then start the localhost server:

```sh
cd ~
xenq new my-website --website
cd my-website
nano main.xq
xenq check main.xq
xenq serve main.xq
```

The CLI prints a URL similar to `http://127.0.0.1:8000/` and attempts to open Android's browser. Keep Termux open while you view the site. Stop the local server with **Ctrl+C**. The server binds to this phone's loopback interface; it is not publicly hosted or accessible from other devices.

Equivalent forms:

```sh
xenq run main.xq --serve
xenq serve main.xq --port 8080
xenq run main.xq --serve --port 8080
xenq serve main.xq --port 0
```

Port `0` asks the operating system to pick an available port; use the URL that XENQ prints. `xenq run main.xq` without `--serve` only creates the static preview file at `.xenq/site/main/index.html`.

## 4. Other shell commands

Run these at the normal `$` prompt, not at `XENQ >`:

| Command | Purpose |
|---|---|
| `xenq` | Open the interactive XENQ terminal. |
| `xenq --version` | Print installed runtime version. |
| `xenq help` | Print command help. |
| `xenq run file.xq` | Execute a program; if it contains WEB, write its preview file. |
| `xenq run file.xq --serve [--port PORT]` | Execute and serve a WEB page on localhost. |
| `xenq serve [file.xq] [--port PORT]` | Serve `main.xq` by default, or another `.xq` file. |
| `xenq check file.xq` | Check syntax without running output or starting a server. |
| `xenq new name` | Create a regular XENQ project. |
| `xenq new name --website` | Create a XENQ WEB/PAINT starter. |
| `xenq init` | Add project files in the current folder without overwriting existing files. |
| `xenq init --website` | Initialize a WEB/PAINT project in the current folder. |
| `xenq config studio-url https://studio.example` | Save the URL opened by `xenq studio`. |
| `xenq studio` | Open the saved `XENQ_STUDIO_URL`, if configured. |
| `xenq update` | Reports that no verified automatic update source is configured. Update using the Git commands above. |
| `xenq uninstall` | Ask for confirmation, then remove the installed runtime and launcher (not projects). |

## 5. Commands inside `XENQ >`

Start the REPL by typing `xenq` at `$`. At the `XENQ >` prompt, enter XENQ **statements** and REPL built-ins—not shell commands:

```text
XENQ > qen name : Text @VEX "XENQ"
XENQ > zha @ITH "Hello from " name "!" @ORU
Hello from XENQ!
XENQ > help
XENQ > history
XENQ > clear
XENQ > reset
XENQ > exit
```

Built-ins: `help`, `history`, `clear`/`cls`, `reset`, `run file.xq`, `run file.xq --serve`, `check file.xq`, `serve [file.xq] [--port PORT]`, `studio`, and `exit`/`quit`.

To create projects, change directories, edit files, update the install, or run shell utilities, first type `exit`. Those are Termux shell commands and work at `$`, not at `XENQ >`. The command is `xenq serve`, not `xenq server`.

## 6. XENQ WEB and PAINT source commands

A small website source can look like this:

```xenq
web page "My Local XENQ Website"
web container site
web heading title "Hello, Termux!" in site
web paragraph message "This page is served by XENQ on localhost." in site
web button action "A display-only button" in site

back "#10101c"
width site 720
space site gap 20
rang title "#ff55aa"
size title 34
font title "Orbitron"
glow title "#ff3399" 18
back action "#e83e9a"
round action 10
```

Supported WEB elements are `container`, `heading`, `paragraph`, and display-only `button`. PAINT commands include:

```text
rang back size font align space glow bord width height round opacity shadow display position
```

Targets must be declared WEB element IDs, except `back "#color"` sets the page background. See [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md) for precise argument rules.

The current generated website is static. Buttons do not navigate or run actions. Routes, forms, login, profile data, images, JavaScript actions, and public internet hosting are not implemented by this Termux runtime.
