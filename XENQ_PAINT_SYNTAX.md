# XENQ PAINT Syntax

## Lexical rules

- One statement per line. Blank lines are ignored.
- `//` starts a comment outside a quoted string.
- Strings use single or double quotes. Escapes supported inside strings: `\\`, `\"`, `\'`, `\n`, `\r`, and `\t`.
- Target IDs match `[A-Za-z][A-Za-z0-9_-]{0,47}` and are case-sensitive.
- Paint target IDs must name a declared WEB element. `page` is the global page target.
- Statements may appear in any order, but WEB elements should be declared before their parent and before PAINT statements for the clearest diagnostics.
- Duplicate element IDs are errors. Repeating a style for one target/property is valid; the last valid value wins and causes a warning.

## Existing XENQ statements

```text
qen name : Text @VEX "XENQ"
qen count : Int @VEX 3
qen price : Float @VEX 2.5
qen enabled : Bool @VEX true
zha @ITH name @ORU
zha @ITH "literal output" @ORU
```

Declaration types are `Text`, `Int`, `Float`, and `Bool`. `qen` and the existing `thar` declaration form are accepted. Text values must be quoted. The existing output syntax remains supported, including an optional trailing semicolon after `@ORU`.

## Small XENQ WEB element grammar

```text
web page "Optional preview tab title"
web container <id>
web container <id> in <container-id>
web heading <id> "Visible text"
web heading <id> "Visible text" in <container-id>
web paragraph <id> "Visible text"
web paragraph <id> "Visible text" in <container-id>
web button <id> "Visible text"
web button <id> "Visible text" in <container-id>
```

A page title statement is optional. The first declared `web page` title is used (later page-title statements currently replace it). Elements are emitted in source order. Only a container may be a parent. Nesting is limited to 12 levels and a page is limited to 300 elements. The button is rendered as a non-interactive preview button (`type="button"`); it has no event handler.

## PAINT command grammar

`<target>` is `page` or a declared element ID. Text values like colors and font names must be quoted.

| Command | Grammar | Effect and allowed values |
|---|---|---|
| `rang` | `rang <target> "<color>"` | Text color. Quoted hex `#RGB`, `#RGBA`, `#RRGGBB`, `#RRGGBBAA`, or `black`, `white`, `red`, `green`, `blue`, `yellow`, `orange`, `purple`, `pink`, `gray`, `grey`, `transparent`. |
| `back` | `back "<color>"` or `back <target> "<color>"` | Page background (short form) or target background. |
| `size` | `size <target> <number>` | Font size, 1–160 pixels. |
| `font` | `font <target> "<font>"` | Whitelist: `Orbitron`, `Space Grotesk`, `DM Mono`, `Arial`, `Georgia`, `system-ui`, `sans-serif`, `serif`, `monospace`. |
| `align` | `align <target> <alignment>` | `left`, `center`, `right`, `justify`. |
| `space` | `space <target> <number>` | Bottom margin, 0–500 pixels. |
| `space` | `space <target> margin <number>` | Bottom margin, 0–500 pixels. |
| `space` | `space <target> padding <number>` | Uniform padding, 0–500 pixels. |
| `space` | `space <target> gap <number>` | Gap, 0–500 pixels. Useful on a container. |
| `glow` | `glow <target> "<color>" [blur]` | Text shadow at zero offset; blur defaults to 18 and may be 0–100 pixels. |
| `bord` | `bord <target> "<color>" [width]` | Solid border; width defaults to 1 and may be 0–20 pixels. |
| `width` | `width <target> <dimension>` | `auto`, 0–2000 pixels, or 0–100 percent. A unitless number means pixels. |
| `height` | `height <target> <dimension>` | Same dimension rules as `width`. |
| `round` | `round <target> <number>` | Corner radius, 0–100 pixels. |
| `opacity` | `opacity <target> <number>` | Decimal value from 0 to 1. |
| `shadow` | `shadow <target> "<color>" [blur]` | Box shadow at zero offset; blur defaults to 18 and may be 0–100 pixels. |
| `display` | `display <target> <mode>` | `block`, `inline`, `inline-block`, `flex`, `grid`, `none`. |
| `position` | `position <target> <mode>` | `static`, `relative`, `absolute`, `sticky`. No offset, z-index, or arbitrary CSS is accepted. |

`space <target> <number>` is shorthand for `space <target> margin <number>`. `glow`, `shadow`, and `bord` accept their optional final numeric argument only in the listed position. Dimensions, font sizes, and other numbers are range-checked. No general CSS strings, URLs, functions, selectors, scripts, style blocks, or property names can be supplied.

## Parsing and diagnostics

- Each malformed statement is reported with its source line. Parsing continues to report independent problems.
- Diagnostics are grouped as XENQ CODE, XENQ WEB, and XENQ PAINT in Studio.
- A PAINT statement targeting an undeclared ID is rejected.
- A PAINT value that fails validation is ignored. A prior valid setting stays in effect.
- A later valid declaration for an already-styled property replaces the previous value and reports a warning.

## Runtime bounds

The browser interpreter accepts up to 250,000 source characters, 5,000 lines, 1,000 output lines, 300 WEB nodes, and 12 nested container levels. The source is not evaluated as JavaScript. The preview renders escaped text with generated styles from the property whitelist.
