# XENQ WEB App Manual

A beginner guide to making website layouts in XENQ Studio—and an honest guide to what is needed for real login, dashboard, and profile pages.

## Important: preview pages versus working app pages

The current XENQ WEB/PAINT runtime can create and style a **static preview document**. It supports containers, headings, paragraphs, and display-only buttons. You can make several page-like sections and style them, but they are all shown together in one preview.

The preview does **not** currently have page routes, clickable navigation, text inputs, forms, button actions, generated-site authentication, or access to Supabase. Therefore, a `web button` is only drawn on screen. It cannot log in, navigate to a dashboard, update a profile, or save data. XENQ Studio's own sign-in protects the editor/cloud projects; it does not sign a visitor into a website in the preview.

Do not deploy the current preview as an app that handles real accounts or private user data. The instructions below explain how to prototype its appearance and what must be implemented before those app features can work.

## Part 1 — Run XENQ WEB/PAINT in Studio

1. Open XENQ Studio and sign into the **Studio** account.
2. The editor starts with the XENQ PAINT landing-page example. You can also use **Open** to load an `.xq` file.
3. Paste or edit XENQ code in the editor.
4. Press **RUN**. The terminal reports XENQ output/errors and the preview shows the rendered WEB elements.
5. The preview also refreshes shortly after edits. Use its refresh control to reload it manually.
6. Select **DESKTOP** or **MOBILE** to inspect the preview at different widths.
7. Use **Download** to save your source locally. **Save cloud** saves to a selected Studio cloud project; it is not the same as saving data from a generated website.

The PAINT panel lists errors by source line and separates **XENQ CODE**, **XENQ WEB**, and **XENQ PAINT** messages. Fix these before relying on the rendered layout.

## Part 2 — Build a multi-section site prototype

Today, make each “page” a named container section. This helps you design a site’s Home, Dashboard, and Profile appearance in one scrollable preview. It does not create separate routes or hide/show sections.

```xenq
web page "Orbit Portal — Layout Prototype"
web container site
web heading brand "ORBIT PORTAL" in site
web paragraph intro "A member space for projects and ideas." in site

web container home in site
web heading home_title "HOME" in home
web paragraph home_copy "A welcome page for your members." in home
web button home_action "VIEW DASHBOARD" in home

web container dashboard in site
web heading dashboard_title "DASHBOARD" in dashboard
web paragraph dashboard_copy "Your activity and saved projects will appear here." in dashboard
web button dashboard_action "OPEN PROFILE" in dashboard

web container profile in site
web heading profile_title "PROFILE" in profile
web paragraph profile_copy "Display name: Demo Member | Email: demo@example.com" in profile
web button profile_action "EDIT PROFILE" in profile

back "#10101c"
width site 760
space site gap 24
rang brand "#62e4e3"
size brand 30
font brand "Orbitron"
space brand 0
rang intro "#c7c7d8"
size intro 16
space intro 12

back home "#1c2632"
width home 100%
space home padding 24
round home 16
bord home "#37505c" 1
rang home_title "#62e4e3"
size home_title 24
rang home_copy "#d8e6e9"
back home_action "#1da9aa"
width home_action 100%
round home_action 9

back dashboard "#211c30"
width dashboard 100%
space dashboard padding 24
round dashboard 16
bord dashboard "#4a3c66" 1
rang dashboard_title "#c4a4ff"
size dashboard_title 24
rang dashboard_copy "#e0d8ed"
back dashboard_action "#7857b7"
width dashboard_action 100%
round dashboard_action 9

back profile "#2c1e2b"
width profile 100%
space profile padding 24
round profile 16
bord profile "#694052" 1
rang profile_title "#ff91c4"
size profile_title 24
rang profile_copy "#f0dce7"
back profile_action "#c24b82"
width profile_action 100%
round profile_action 9
```

This produces three styled sections to review in the preview. The action buttons are decorative in this runtime. The email and display name above are literal sample text, not account data—replace them with non-sensitive placeholder copy as needed.

### Element and style rules

- Give every element a unique ID, such as `dashboard_title`.
- Declare the WEB element before styling it.
- Use that ID as the PAINT target: `rang dashboard_title "#c4a4ff"`.
- Nest elements using `in parent_id`. A parent must be a `web container`.
- The global page background uses `back "#10101c"`.
- Text/color values are quoted; numeric dimensions are not quoted.
- The last valid style for the same property wins; Studio shows a warning.
- The current renderer supports `container`, `heading`, `paragraph`, and display-only `button`. See [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md) for all commands and limits.

## Part 3 — What a real login → dashboard → profile app needs

A functional app is not just three designed screens. It needs all of these capabilities, none of which the current preview provides:

1. **Routes and navigation** — e.g. `/login`, `/dashboard`, `/profile`; links/buttons must navigate, browser back must work, and unknown routes need a defined result.
2. **Form and input elements** — email/password fields, labels, validation, submit behavior, and accessible error/loading states.
3. **Authentication actions** — sign-up, sign-in, session restoration, protected-route redirects, and sign-out.
4. **User-scoped data** — profile reads/updates must be tied to the verified signed-in user. Private records must be protected by Supabase Row Level Security (RLS), not just hidden in the interface.
5. **Application runtime** — event handlers must run in a carefully designed trusted runtime. The current preview is deliberately sandboxed and disallows scripts and network access. Do not solve this by removing the sandbox or evaluating source with `eval`.
6. **Production tests** — verify direct route entry, expired sessions, failed logins, sign-out, mobile layout, and attempts by one account to read another account's data.

### Safe future implementation sequence

If you are extending XENQ itself to generate real apps, implement and test the platform in this order:

1. Add a parsed page/route model and a real navigation renderer.
2. Add safe form/input element definitions, validation rules, and explicit action declarations. Keep arbitrary JavaScript out of XENQ source.
3. Add a trusted host-side runtime for supported actions; keep the visual preview sandboxed and pass only validated messages across a narrow bridge.
4. Add a public-client authentication adapter for Supabase. Only a publishable/anon key may be used in a browser; never include a service-role key in the generated app.
5. Define database schema and RLS policies. A user's profile policy should match the authenticated user ID (for example, `auth.uid() = user_id`) for both reads and writes.
6. Add protected routes and session-aware redirects: signed-out visitors go to login; signed-in visitors can open dashboard/profile; sign-out clears the session and returns to login.
7. Add automated authorization tests with two separate users. Confirm neither can read or change the other's profile by changing a URL or request.
8. Only after these are implemented and tested should the app be described as supporting working login or private profiles.

Until these language/runtime features exist, a real app's interactive behavior must be implemented in a conventional trusted React application or another supported application framework. XENQ Studio cloud authentication is only for the Studio workspace; it does not automatically transfer to another website.

## Current feature checklist

| Capability | Available in preview now? |
|---|---|
| Styled landing page and multi-section layouts | Yes |
| Headings, paragraphs, containers | Yes |
| Display-only buttons | Yes |
| PAINT colors, typography, spacing, borders, shadows, sizing | Yes, within the documented whitelist |
| Separate pages/routes and clickable navigation | No |
| Login/signup forms for the generated website | No |
| Dashboard protected by website login | No |
| Real user profile or profile updates | No |
| Generated website reads/writes Supabase | No |
| Studio user login and cloud projects | Yes, separate from the preview website |

## References

- [XENQ_PAINT_GUIDE.md](XENQ_PAINT_GUIDE.md) — beginner PAINT guide.
- [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md) — precise supported grammar.
- [XENQ_PAINT_EXAMPLES.md](XENQ_PAINT_EXAMPLES.md) — runnable design examples.
- [examples/paint-landing-page.xq](examples/paint-landing-page.xq) — complete source loaded as the starter.
