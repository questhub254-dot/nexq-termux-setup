// Five-page-style XENQ WEB test: login, dashboard, profile, notepad, and trash.
// This runtime currently renders sections and display-only buttons; navigation,
// authentication, form inputs, and saving notes are not implemented yet.

web page "NEXUS // Personal Workspace"
web container app
web heading brand "NEXUS" in app
web paragraph tagline "PERSONAL SYSTEMS CONSOLE  /  XENQ WEB TEST" in app
web container navigation in app
web button nav_login "01  LOGIN" in navigation
web button nav_dashboard "02  DASHBOARD" in navigation
web button nav_profile "03  PROFILE" in navigation
web button nav_notes "04  NOTEPAD" in navigation
web button nav_trash "05  TRASH" in navigation

web container login_page in app
web heading login_title "01 / LOGIN" in login_page
web paragraph login_hint "IDENTITY GATE  //  PREVIEW ONLY" in login_page
web paragraph email_field "EMAIL  [ user@example.com ]" in login_page
web paragraph password_field "PASSWORD  [ •••••••••••• ]" in login_page
web button login_action "AUTHENTICATE" in login_page

web container dashboard_page in app
web heading dashboard_title "02 / DASHBOARD" in dashboard_page
web paragraph dashboard_status "SYSTEM STATUS: NOMINAL  /  3 ACTIVE PROJECTS" in dashboard_page
web paragraph dashboard_summary "Welcome back, Operator. Your workspace is ready." in dashboard_page
web button dashboard_action "OPEN RECENT PROJECT" in dashboard_page

web container profile_page in app
web heading profile_title "03 / PROFILE" in profile_page
web paragraph profile_name "DISPLAY NAME  /  NOVA OPERATOR" in profile_page
web paragraph profile_email "EMAIL  /  nova@example.com" in profile_page
web paragraph profile_plan "ACCESS TIER  /  EXPLORER" in profile_page
web button profile_action "EDIT PROFILE" in profile_page

web container notepad_page in app
web heading notes_title "04 / NOTEPAD" in notepad_page
web paragraph notes_hint "QUICK NOTE  /  LOCAL PREVIEW, NOT SAVED" in notepad_page
web paragraph notes_content "Remember: build boldly, test carefully, and leave the system better than you found it." in notepad_page
web button notes_action "SAVE NOTE" in notepad_page

web container trash_page in app
web heading trash_title "05 / TRASH" in trash_page
web paragraph trash_hint "RECYCLE BUFFER  /  2 ITEMS" in trash_page
web paragraph trash_item_one "x_old-layout.xq  ·  DELETED TODAY" in trash_page
web paragraph trash_item_two "draft-notes.txt  ·  DELETED YESTERDAY" in trash_page
web button trash_action "RESTORE SELECTED" in trash_page

back "#080b14"
font app "DM Mono"
width app 880
space app gap 20
rang brand "#55f6df"
size brand 34
font brand "Orbitron"
glow brand "#24e8d1" 16
space brand 0
rang tagline "#8593aa"
size tagline 11
space tagline 12
back navigation "#111827"
width navigation 100%
display navigation grid
space navigation padding 12
round navigation 12
bord navigation "#263447" 1
back nav_login "#172333"
back nav_dashboard "#172333"
back nav_profile "#172333"
back nav_notes "#172333"
back nav_trash "#172333"
rang nav_login "#55f6df"
rang nav_dashboard "#55f6df"
rang nav_profile "#55f6df"
rang nav_notes "#55f6df"
rang nav_trash "#55f6df"

back login_page "#111827"
back dashboard_page "#111827"
back profile_page "#111827"
back notepad_page "#111827"
back trash_page "#111827"
width login_page 100%
width dashboard_page 100%
width profile_page 100%
width notepad_page 100%
width trash_page 100%
space login_page padding 22
space dashboard_page padding 22
space profile_page padding 22
space notepad_page padding 22
space trash_page padding 22
round login_page 14
round dashboard_page 14
round profile_page 14
round notepad_page 14
round trash_page 14
bord login_page "#243346" 1
bord dashboard_page "#243346" 1
bord profile_page "#243346" 1
bord notepad_page "#243346" 1
bord trash_page "#243346" 1

rang login_title "#55f6df"
rang dashboard_title "#55f6df"
rang profile_title "#55f6df"
rang notes_title "#55f6df"
rang trash_title "#ff6e9c"
size login_title 22
size dashboard_title 22
size profile_title 22
size notes_title 22
size trash_title 22
font login_title "Orbitron"
font dashboard_title "Orbitron"
font profile_title "Orbitron"
font notes_title "Orbitron"
font trash_title "Orbitron"
glow login_title "#24e8d1" 10
glow dashboard_title "#24e8d1" 10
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
