# Install XENQ in Android Termux

This repository adds a real Python-standard-library CLI for the XENQ language. It does not replace XENQ Studio. The browser Studio remains in this repository; the CLI runtime is installed separately under Termux's `$PREFIX`.

## Requirements

- Android with the official Termux app (preferably from F-Droid or GitHub releases).
- Internet access for the initial `git clone` and, only if missing, Termux's Python package.
- No root access, pip, npm, or local web server is required for XENQ programs.

## Install once

In Termux:

```sh
pkg update
pkg install git
cd ~
git clone https://github.com/questhub254-dot/nexq-termux-setup.git
cd nexq-termux-setup
bash install.sh
```

The installer checks for Termux's `$PREFIX` and `pkg`, installs Termux's `python` package if Python 3.10+ is missing, copies only the runtime to `$PREFIX/share/xenq`, creates `$PREFIX/bin/xenq`, marks the launcher executable, and verifies `xenq --version`. It uses no pip dependencies. It does not install root-wide files.

If the repo's default branch or URL changes, clone the repository URL shown on GitHub and follow the same steps. Don't run the installer as root.

## Verify global installation

```sh
xenq --version
xenq help
cd /tmp
xenq --version
```

The last command checks that XENQ works outside the checkout. The installed runtime is under `$PREFIX/share/xenq`, so it does not depend on the working directory. It remains installed when Termux closes; do not delete the install directory if you want to keep using it.

## Create and run a program

```sh
cd ~
xenq new my-project
cd my-project
xenq run main.xq
xenq check main.xq
```

This creates `main.xq`, `README.md`, and `xenq.config`. Existing paths are never overwritten. `xenq init` creates those files in the current directory and also refuses to overwrite any of them.

For a WEB/PAINT example:

```sh
xenq new my-website --website
cd my-website
xenq check main.xq
xenq run main.xq
```

The run writes `.xenq/site/main/index.html`. If Termux:API or a compatible browser opener is available, XENQ asks Android to open the preview. Otherwise open the printed file path in a browser. It is a static preview, not a hosted website.

## Use the interactive terminal

```sh
xenq
```

Type XENQ statements at `XENQ >`. For example:

```text
qen name : Text @VEX "XENQ"
zha @ITH "Hello from " name "!" @ORU
```

Interactive commands: `help`, `clear`, `history`, `reset`, `run <file.xq>`, `check <file.xq>`, `exit`. Up/down history is available when Python's optional `readline` module ships with the Termux Python build. XENQ input is never passed to the operating-system shell.

## XENQ Studio shortcut

`xenq studio` opens `XENQ_STUDIO_URL` if set. Or save your chosen URL once:

```sh
xenq config studio-url https://your-studio.example
xenq studio
```

Studio is optional and is not started locally by this CLI.

## Update and uninstall

`xenq update` intentionally does not download anything: this project has no signed/verified release feed configured. It prints that no update was attempted. To upgrade, use the reviewed repository's install script after pulling the intended revision:

```sh
cd ~/nexq-termux-setup
git pull --ff-only
bash install.sh
```

Uninstall is interactive and removes only `$PREFIX/share/xenq` plus `$PREFIX/bin/xenq`:

```sh
xenq uninstall
```

It asks for confirmation. User-created projects and their `.xq` files are outside the installation directory and are not deleted.

See [CLI_COMMANDS.md](CLI_COMMANDS.md), [XENQ_RUNTIME.md](XENQ_RUNTIME.md), and [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for details.
