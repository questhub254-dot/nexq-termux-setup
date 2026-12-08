# XENQ Termux Troubleshooting

## `xenq: command not found`

1. Confirm the installer completed successfully in Termux.
2. Check `echo "$PREFIX"` and `ls "$PREFIX/bin/xenq"`.
3. Check `echo "$PATH"` includes `$PREFIX/bin` (Termux normally configures this automatically).
4. If the launcher is missing, return to the checkout and run `bash install.sh` again.
5. Close and reopen Termux after installation if the shell still has an old PATH.

## Installer says Termux was not detected

Run `bash install.sh` inside the Android Termux app, not Windows, a desktop Linux shell, or an SSH shell with no Termux environment. The installer expects Termux's `$PREFIX` and package manager.

## Python version or package issue

XENQ needs Python 3.10 or later. Run `pkg update && pkg install python`. XENQ uses only Python's standard library; do not install dependencies with pip.

## `File not found` or extension error

Check your current directory with `pwd` and list files with `ls`. XENQ source filenames must end in `.xq`; use `xenq run ./main.xq` when needed. File names are case-sensitive on Android/Linux.

## Syntax error with a line number

Run `xenq check main.xq` to show diagnostics without executing output or generating a preview. Supported source forms are documented in [XENQ_RUNTIME.md](XENQ_RUNTIME.md) and [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md). This CLI is a subset, not the complete XENQ language; unsupported statements are reported rather than silently executed.

## WEB preview did not open

`xenq run` creates `.xenq/site/<file-name>/index.html`. Check the printed path. You can open that file in a browser manually. Automatic opening looks for `termux-open`, `termux-open-url`, `xdg-open`, or the Python browser opener. Termux:API may be required for Android browser integration. The preview is static; buttons do not navigate or run actions.

## `xenq studio` says not configured

Set `XENQ_STUDIO_URL` in the shell or configure it once:

```sh
xenq config studio-url https://your-studio.example
xenq studio
```

This opens a hosted Studio URL; the CLI does not start a development server.

## `xenq update` says no verified source

This is intentional. There is no signed release channel configured, so XENQ does not download and execute unverified update scripts. Update only from a source you trust, inspect changes, then run `bash install.sh` from the reviewed checkout.

## Uninstall safety refusal

The uninstaller requires a Termux `$PREFIX`, verifies its exact install path, and refuses symlink paths. Run it from the installed Termux launcher: `xenq uninstall`. It asks for confirmation and never removes user project directories.
