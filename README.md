# XENQ Studio — Supabase starter

A browser-based XENQ Studio starter with:
- Supabase email/password sign-up and sign-in
- User profile/settings bootstrap through the database trigger
- Cloud workspaces and projects
- `.xq` file saving/loading
- A custom alien-themed IDE layout and glyph keyboard
- A deliberately small browser interpreter for the initial XENQ syntax

## Requirements
- Node.js 20 or newer (Node 22 LTS recommended)
- A Supabase project with the XENQ tables and RLS policies created

## Setup
1. Extract this project.
2. Open its folder in VS Code.
3. Copy `.env.example` to `.env.local`.
4. Fill in `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`.
5. In the VS Code terminal run:

   ```bash
   npm install
   npm run dev
   ```

6. Open the local URL printed by Vite.

Never put a Supabase secret/service-role key in this frontend. Only the publishable key belongs here.
Add your deployed website URL to Supabase Authentication > URL Configuration when deploying.

## Important current limitations
- The interpreter is a learning prototype, not the complete XENQ language or a secure native compiler.
- Cloud access depends on the database schema and RLS policies. Public visibility is read-only in this starter.
- This project does not yet implement account email verification callbacks, password reset UI, team invitations, or a native `xenq` CLI.
- Do not expose the Supabase secret key in the browser. For privileged operations, add a trusted server-side API later.
