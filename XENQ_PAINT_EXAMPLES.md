# XENQ PAINT Examples

## Complete styled landing page

This program runs in the current interpreter and creates a real, isolated browser preview. It uses no hand-written HTML or CSS. It is also available as [examples/paint-landing-page.xq](examples/paint-landing-page.xq) and is loaded when a new Studio session opens.

```xenq
web page "XENQ STUDIO | Create beyond limits"
web container hero
web heading title "XENQ STUDIO" in hero
web paragraph subtitle "Create beyond limits. Build the next strange, beautiful thing." in hero
web container panel in hero
web paragraph intro "A native visual language, rendered safely in your browser." in panel
web button launch "ENTER THE XENQ UNIVERSE" in panel

back "#10101c"
font hero "Space Grotesk"
width hero 680
align hero center
space hero gap 18
rang title "#ff3399"
size title 42
font title "Orbitron"
align title center
glow title "#ff3399" 24
space title 8
rang subtitle "#c7c7d8"
size subtitle 17
align subtitle center
back panel "#1b1b2a"
width panel 100%
space panel padding 28
round panel 18
bord panel "#393950" 1
shadow panel "#05050b" 24
rang intro "#ededf7"
size intro 15
align intro center
back launch "#ff3399"
width launch 100%
round launch 10
glow launch "#ff3399" 18
align launch center
```

## Global background and an element background

```xenq
web container panel
web paragraph note "A quiet panel on a deep background." in panel
back "#10101c"
back panel "#24243a"
space panel padding 24
round panel 14
```

## Typography and glow

```xenq
web heading title "Beyond the known"
web paragraph subtitle "A smaller supporting line."
rang title "#ff3399"
size title 40
font title "Orbitron"
align title center
glow title "#ff3399" 22
rang subtitle "#c7c7d8"
size subtitle 16
align subtitle center
```

## Borders, spacing, and dimensions

```xenq
web container card
web paragraph copy "A contained block with a soft edge."
width card 720
space card padding 24
space card gap 12
bord card "#45455c" 1
round card 16
shadow card "#000000" 20
```

## Working with the existing XENQ output syntax

```xenq
qen message : Text @VEX "The page is ready"
zha @ITH message @ORU

web heading status "The page is ready"
rang status "#6bffbd"
```

PAINT colors, dimensions, and fonts are validated; malformed values appear in Studio’s XENQ PAINT diagnostics. See [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md) for all currently implemented forms and limits. Hover styles, transitions, gradients, images, forms, and advanced responsive layout are not included yet.
