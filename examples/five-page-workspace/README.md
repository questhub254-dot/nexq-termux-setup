# Five-section XENQ WEB test

This example has login, dashboard, profile, notepad, and trash sections, styled with XENQ PAINT.

From Termux:

```sh
xenq check main.xq
xenq serve main.xq
```

If the example is in a different folder, `cd` to `examples/five-page-workspace` first or pass the `.xq` file path to `xenq serve`.

The current XENQ WEB runtime renders these as five stacked sections on one page. Its buttons are display-only: routing, real login/authentication, forms, profile persistence, and note/trash storage are not implemented yet.