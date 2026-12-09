# XENQ Studio — Supabase starter

A browser-based XENQ Studio starter with:
- Supabase email/password sign-up and sign-in
- User profile/settings bootstrap through the database trigger
- Cloud workspaces and projects
- `.xq` file saving/loading
- A custom alien-themed IDE layout with portable XENQ-token keyboard, CAPS, SPACE, TAB, ENTER and BACKSPACE
- A browser interpreter for the existing XENQ declarations/output plus safe XENQ WEB preview nodes and XENQ PAINT styling
- A sandboxed live website preview with desktop/mobile viewport controls and source-line diagnostics

## Requirements
- Node.js 20 or newer (Node 22 LTS recommended)
- A Supabase project with the XENQ tables and RLS policies created

## Setup
1. Extract this project.
2. Open its folder in VS Code.
3. Copy `.env.example` to `.env.local` (use the Supabase project root URL, without `/rest/v1`).
4. Fill in `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`.
5. In the VS Code terminal run:

   ```bash
   npm install
   npm run dev
   ```

6. Open the local URL printed by Vite.

## XENQ PAINT
The Studio starts with a working landing-page program in `examples/paint-landing-page.xq`. Press **RUN** to render it; edits also update the preview automatically. Read `XENQ_PAINT_GUIDE.md`, `XENQ_PAINT_SYNTAX.md`, and `XENQ_PAINT_EXAMPLES.md` for the supported grammar and current limitations. Parser and renderer regression tests run with `npm test`.

## Termux command-line runtime
This repository also contains a modular standard-library Python CLI for Termux. Install from a checked-out copy with `bash install.sh`; it creates the global `xenq` command under Termux `$PREFIX/bin` and installs runtime files under `$PREFIX/share/xenq`. It is independent of the web Studio and requires no npm server to run XENQ programs. See `TERMUX_INSTALL.md`, `CLI_COMMANDS.md`, `XENQ_RUNTIME.md`, and `TROUBLESHOOTING.md`. Run CLI tests with `python -m unittest discover -s tests -p 'test_xenq_cli.py' -v` on Python 3.10+.

For the Termux commands at a glance, see `XENQ_TERMUX_COMMANDS.md`. The Termux runtime now supports distinct `web page` routes and internal `web link` navigation served on loopback; the browser-based Studio preview remains a single-page renderer for now.

Never put a Supabase secret/service-role key in this frontend. Only a publishable key or legacy anon key belongs here. Set the same two `VITE_` variables in Vercel Project Settings → Environment Variables for Preview and Production, then redeploy; Vite embeds them at build time.

## Production security checklist
- Apply and review `supabase/migrations/20261208000000_secure_xenq_rls.sql` against the real table columns before deploying. It replaces existing policies on the three named tables; back up/reconcile existing policies and duplicate project filenames first.
- Confirm Supabase Auth site URL and redirect URLs include the deployed Vercel domain.
- Public workspaces are readable by anyone, including project files; writes remain restricted to the workspace and project owner. Private workspaces are owner-only. Do not rely on UI filtering for authorization—RLS is the security boundary.
- Vercel serves the Vite SPA fallback and security headers from `vercel.json`. If using a non-Supabase custom API host, update the CSP `connect-src` allowlist.
- Never configure a service-role/secret key as a `VITE_` variable. Those values are shipped to browsers.

## Important current limitations
- The browser interpreter remains a learning implementation, not the complete XENQ language or a native compiler. Its currently implemented WEB elements are containers, headings, paragraphs, and display-only buttons.
- PAINT validates a documented property/value set. Gradients, hover rules, transitions, animations, responsive breakpoints, images, links, forms, and advanced flex/grid configuration are not implemented yet.
- Cloud access depends on the database schema and RLS policies. Public visibility is read-only in this starter.
- This project does not yet implement account email verification callbacks, password reset UI, team invitations, or a native `xenq` CLI.
- Do not expose the Supabase secret key in the browser. For privileged operations, add a trusted server-side API later.

## XENQ INJECTION GUARD

The Termux runtime includes a defensive `xenq injection` module for authorized source and loopback application testing. It checks SQL, XSS, command, NoSQL, LDAP, XML/XXE, SSTI, path traversal, header injection, and SSRF patterns, discovers input points, records detected/suspected/verified/remediated findings, and generates TXT/JSON/HTML reports.

```sh
xenq injection help
xenq injection authorize http://127.0.0.1:8000
xenq injection scan --source ./app
xenq injection xss --target http://127.0.0.1:8000 --active --confirm-active
xenq injection report --name weekly-review
```

Remote active scanning is refused. Active checks require loopback authorization and confirmation. See `XENQ_INJECTION_GUARD.md`.
