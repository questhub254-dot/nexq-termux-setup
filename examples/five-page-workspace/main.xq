// Five real XENQ WEB routes connected with internal links.
// This is a front-end demonstration: auth, note persistence, and trash actions are still static.

web page login "NEXUS / Login"
web page dashboard "NEXUS / Dashboard"
web page profile "NEXUS / Profile"
web page notepad "NEXUS / Notepad"
web page trash "NEXUS / Trash"

web container login_shell in login
web heading login_brand "NEXUS" in login_shell
web paragraph login_tagline "PERSONAL SYSTEMS CONSOLE" in login_shell
web container login_nav in login_shell
web link login_to_dashboard "DASHBOARD" to dashboard in login_nav
web link login_to_profile "PROFILE" to profile in login_nav
web link login_to_notes "NOTEPAD" to notepad in login_nav
web link login_to_trash "TRASH" to trash in login_nav
web heading login_title "IDENTITY GATE" in login_shell
web paragraph login_hint "LOGIN PAGE / AUTHENTICATION IS NOT CONNECTED YET" in login_shell
web paragraph email_field "EMAIL / user@example.com" in login_shell
web paragraph password_field "PASSWORD / demo-only placeholder" in login_shell
web button login_action "AUTHENTICATE (DEMO)" in login_shell

web container dashboard_shell in dashboard
web heading dashboard_brand "NEXUS" in dashboard_shell
web container dashboard_nav in dashboard_shell
web link dashboard_to_login "LOGIN" to login in dashboard_nav
web link dashboard_to_profile "PROFILE" to profile in dashboard_nav
web link dashboard_to_notes "NOTEPAD" to notepad in dashboard_nav
web link dashboard_to_trash "TRASH" to trash in dashboard_nav
web heading dashboard_title "DASHBOARD" in dashboard_shell
web paragraph dashboard_status "SYSTEM STATUS: NOMINAL / 3 ACTIVE PROJECTS" in dashboard_shell
web paragraph dashboard_summary "Welcome back, Operator. Your workspace is ready." in dashboard_shell
web button dashboard_action "OPEN RECENT PROJECT (DEMO)" in dashboard_shell

web container profile_shell in profile
web heading profile_brand "NEXUS" in profile_shell
web container profile_nav in profile_shell
web link profile_to_login "LOGIN" to login in profile_nav
web link profile_to_dashboard "DASHBOARD" to dashboard in profile_nav
web link profile_to_notes "NOTEPAD" to notepad in profile_nav
web link profile_to_trash "TRASH" to trash in profile_nav
web heading profile_title "PROFILE" in profile_shell
web paragraph profile_name "DISPLAY NAME / NOVA OPERATOR" in profile_shell
web paragraph profile_email "EMAIL / nova@example.com" in profile_shell
web paragraph profile_plan "ACCESS TIER / EXPLORER" in profile_shell
web button profile_action "EDIT PROFILE (DEMO)" in profile_shell

web container notepad_shell in notepad
web heading notepad_brand "NEXUS" in notepad_shell
web container notepad_nav in notepad_shell
web link notepad_to_login "LOGIN" to login in notepad_nav
web link notepad_to_dashboard "DASHBOARD" to dashboard in notepad_nav
web link notepad_to_profile "PROFILE" to profile in notepad_nav
web link notepad_to_trash "TRASH" to trash in notepad_nav
web heading notes_title "NOTEPAD" in notepad_shell
web paragraph notes_hint "QUICK NOTE / LOCAL PREVIEW, NOT SAVED" in notepad_shell
web paragraph notes_content "Remember: build boldly, test carefully, and leave the system better than you found it." in notepad_shell
web button notes_action "SAVE NOTE (DEMO)" in notepad_shell

web container trash_shell in trash
web heading trash_brand "NEXUS" in trash_shell
web container trash_nav in trash_shell
web link trash_to_login "LOGIN" to login in trash_nav
web link trash_to_dashboard "DASHBOARD" to dashboard in trash_nav
web link trash_to_profile "PROFILE" to profile in trash_nav
web link trash_to_notes "NOTEPAD" to notepad in trash_nav
web heading trash_title "TRASH" in trash_shell
web paragraph trash_hint "RECYCLE BUFFER / 2 ITEMS" in trash_shell
web paragraph trash_item_one "x_old-layout.xq / DELETED TODAY" in trash_shell
web paragraph trash_item_two "draft-notes.txt / DELETED YESTERDAY" in trash_shell
web button trash_action "RESTORE SELECTED (DEMO)" in trash_shell

back "#080b14"
font login "DM Mono"
font dashboard "DM Mono"
font profile "DM Mono"
font notepad "DM Mono"
font trash "DM Mono"
width login_shell 760
width dashboard_shell 760
width profile_shell 760
width notepad_shell 760
width trash_shell 760
space login_shell gap 18
space dashboard_shell gap 18
space profile_shell gap 18
space notepad_shell gap 18
space trash_shell gap 18
rang login_brand "#55f6df"
rang dashboard_brand "#55f6df"
rang profile_brand "#55f6df"
rang notepad_brand "#55f6df"
rang trash_brand "#55f6df"
size login_brand 30
size dashboard_brand 30
size profile_brand 30
size notepad_brand 30
size trash_brand 30
font login_brand "Orbitron"
font dashboard_brand "Orbitron"
font profile_brand "Orbitron"
font notepad_brand "Orbitron"
font trash_brand "Orbitron"
glow login_brand "#24e8d1" 14
glow dashboard_brand "#24e8d1" 14
glow profile_brand "#24e8d1" 14
glow notepad_brand "#24e8d1" 14
glow trash_brand "#24e8d1" 14

space login_nav gap 6
space dashboard_nav gap 6
space profile_nav gap 6
space notepad_nav gap 6
space trash_nav gap 6
back login_nav "#111827"
back dashboard_nav "#111827"
back profile_nav "#111827"
back notepad_nav "#111827"
back trash_nav "#111827"
space login_nav padding 8
space dashboard_nav padding 8
space profile_nav padding 8
space notepad_nav padding 8
space trash_nav padding 8
round login_nav 10
round dashboard_nav 10
round profile_nav 10
round notepad_nav 10
round trash_nav 10

back login_shell "#111827"
back dashboard_shell "#111827"
back profile_shell "#111827"
back notepad_shell "#111827"
back trash_shell "#111827"
space login_shell padding 22
space dashboard_shell padding 22
space profile_shell padding 22
space notepad_shell padding 22
space trash_shell padding 22
round login_shell 16
round dashboard_shell 16
round profile_shell 16
round notepad_shell 16
round trash_shell 16
bord login_shell "#243346" 1
bord dashboard_shell "#243346" 1
bord profile_shell "#243346" 1
bord notepad_shell "#243346" 1
bord trash_shell "#243346" 1
shadow login_shell "#03060c" 18
shadow dashboard_shell "#03060c" 18
shadow profile_shell "#03060c" 18
shadow notepad_shell "#03060c" 18
shadow trash_shell "#03060c" 18

rang login_title "#55f6df"
rang dashboard_title "#55f6df"
rang profile_title "#55f6df"
rang notes_title "#55f6df"
rang trash_title "#ff6e9c"
size login_title 24
size dashboard_title 24
size profile_title 24
size notes_title 24
size trash_title 24
font login_title "Orbitron"
font dashboard_title "Orbitron"
font profile_title "Orbitron"
font notes_title "Orbitron"
font trash_title "Orbitron"
glow login_title "#24e8d1" 9
glow dashboard_title "#24e8d1" 9
rang login_tagline "#8593aa"
rang login_hint "#8c9bb2"
rang dashboard_status "#7dffb3"
rang dashboard_summary "#d8e2f0"
rang profile_name "#d8e2f0"
rang profile_email "#d8e2f0"
rang profile_plan "#d8e2f0"
rang notes_hint "#8c9bb2"
rang notes_content "#d8e2f0"
rang trash_hint "#ff9bb8"
rang trash_item_one "#d8e2f0"
rang trash_item_two "#a6b0c1"
size login_tagline 12
size login_hint 12
size dashboard_status 12
size dashboard_summary 15
size profile_name 14
size profile_email 14
size profile_plan 14
size notes_hint 12
size notes_content 14
size trash_hint 12
size trash_item_one 13
size trash_item_two 13

back login_action "#1a8f83"
back dashboard_action "#1a8f83"
back profile_action "#1a8f83"
back notes_action "#1a8f83"
back trash_action "#a83f64"
width login_action 100%
width dashboard_action 100%
width profile_action 100%
width notes_action 100%
width trash_action 100%
round login_action 8
round dashboard_action 8
round profile_action 8
round notes_action 8
round trash_action 8
