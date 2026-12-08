# XENQ PAINT Guide

XENQ PAINT is the style layer of XENQ. It reads a small, validated set of styling statements and renders them inside XENQ Studio’s isolated website preview. You do not write HTML or CSS.

## Your first page

1. Sign in to XENQ Studio.
2. The editor opens with a complete XENQ PAINT landing-page example.
3. Press **RUN**. The terminal runs XENQ and the right-hand preview renders the page.
4. Edit a string, color, size, or target ID. The preview refreshes automatically after a short pause. **Refresh preview** forces a reload.
5. Choose **DESKTOP** or **MOBILE** to change the preview viewport.

The full working program is also in [examples/paint-landing-page.xq](examples/paint-landing-page.xq). The command-by-command grammar is in [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md).

## How a page is built

XENQ PAINT styles elements; it does not invent a target from a variable name. For now the small XENQ WEB foundation declares real preview elements:

- `web container id` creates a container.
- `web heading id "Text"` creates a heading.
- `web paragraph id "Text"` creates a paragraph.
- `web button id "Text"` creates a non-scripted preview button.
- Add `in parentId` to nest an element inside a declared container.

Each `id` is the target name used by PAINT. Declare elements before styling them. Parent containers must exist and nesting is limited to 12 levels. At most 300 elements are accepted.

## The PAINT commands that work today

- `rang target "#rrggbb"` sets text color.
- `back "#rrggbb"` sets the page background; `back target "#rrggbb"` sets an element background.
- `size target 38` sets font size in pixels.
- `font target "Orbitron"` selects one of the documented font stacks.
- `align target center` sets text alignment.
- `space target 20` sets bottom margin; `space target padding 20`, `space target margin 20`, and `space target gap 20` are also supported.
- `glow target "#ff3399"` creates a text glow; an optional blur number can follow.
- `bord target "#393950"` creates a 1px solid border; an optional border width can follow.
- `width target 80%` and `height target 240` set bounded dimensions.
- `round target 12` sets border radius.
- `opacity target 0.8` sets opacity.
- `shadow target "#05050b"` sets a box shadow; an optional blur number can follow.
- `display target flex` accepts `block`, `inline`, `inline-block`, `flex`, `grid`, or `none`.
- `position target relative` accepts `static`, `relative`, `absolute`, or `sticky`.

Colors are quoted hex colors (`#RGB`, `#RGBA`, `#RRGGBB`, `#RRGGBBAA`) or a small set of basic named colors. Numeric ranges and supported values are checked. Unsupported CSS is rejected, not passed through.

## Feedback and errors

The preview panel separates **XENQ CODE**, **XENQ WEB**, and **XENQ PAINT** diagnostics. Each message includes the source line. Repeating a valid setting for the same target/property is allowed; the last valid value wins and Studio shows a warning. A rejected value does not erase the last valid style.

The terminal continues to show output from existing `zha @ITH ... @ORU` programs. Existing declarations, output, local file open/download, cloud projects, authentication, and the custom keyboard remain available.

## Safety and current scope

The preview is an iframe with an empty sandbox, a restrictive content-security policy, escaped text, a fixed element vocabulary, and a whitelist of style properties/values. XENQ source cannot run JavaScript, create arbitrary HTML, load images, or send network requests from the preview.

The implemented WEB foundation currently creates containers, headings, paragraphs, and display-only buttons. Gradients, hover rules, transitions, animations, responsive breakpoints, CSS grid templates, custom property definitions/themes, images, links, navigation, forms, and input fields are **not implemented**. `display flex/grid` changes the selected element’s display mode; advanced layout controls are not implied. These can be added as explicit, validated language features later.

## Full reference

- [XENQ_PAINT_SYNTAX.md](XENQ_PAINT_SYNTAX.md) — grammar, parameters, limits, and error rules.
- [XENQ_PAINT_EXAMPLES.md](XENQ_PAINT_EXAMPLES.md) — complete page and focused command examples.
