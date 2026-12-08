# XENQ Studio — Supabase starter

A browser-based XENQ Studio starter with:
- Supabase email/password sign-up and sign-in
- User profile/settings bootstrap through the database trigger
- Cloud workspaces and projects
- `.xq` file saving/loading
- A custom alien-themed IDE layout with portable XENQ-token keyboard, CAPS, SPACE, TAB, ENTER and BACKSPACE
- A deliberately small browser interpreter for the initial XENQ syntax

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

Never put a Supabase secret/service-role key in this frontend. Only a publishable key or legacy anon key belongs here. Set the same two `VITE_` variables in Vercel Project Settings → Environment Variables for Preview and Production, then redeploy; Vite embeds them at build time.

## Production security checklist
- Apply and review `supabase/migrations/20261208000000_secure_xenq_rls.sql` against the real table columns before deploying. It replaces existing policies on the three named tables; back up/reconcile existing policies and duplicate project filenames first.
- Confirm Supabase Auth site URL and redirect URLs include the deployed Vercel domain.
- Public workspaces are readable by anyone, including project files; writes remain restricted to the workspace and project owner. Private workspaces are owner-only. Do not rely on UI filtering for authorization—RLS is the security boundary.
- Vercel serves the Vite SPA fallback and security headers from `vercel.json`. If using a non-Supabase custom API host, update the CSP `connect-src` allowlist.
- Never configure a service-role/secret key as a `VITE_` variable. Those values are shipped to browsers.

## Important current limitations
- The interpreter is a learning prototype, not the complete XENQ language or a secure native compiler.
- Cloud access depends on the database schema and RLS policies. Public visibility is read-only in this starter.
- This project does not yet implement account email verification callbacks, password reset UI, team invitations, or a native `xenq` CLI.
- Do not expose the Supabase secret key in the browser. For privileged operations, add a trusted server-side API later.
