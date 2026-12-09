# Five-section XENQ WEB test

This example has five distinct local routes—login, dashboard, profile, notepad, and trash—connected with internal links and styled with XENQ PAINT.

From Termux:

```sh
xenq check main.xq
xenq serve main.xq
```

If the example is in a different folder, `cd` to `examples/five-page-workspace` first or pass the `.xq` file path to `xenq serve`.

The Termux XENQ WEB runtime serves these as five separate routes, and nav links open the corresponding pages. Buttons remain display-only: real login/authentication, forms, profile persistence, notepad storage, and trash actions are not implemented yet.