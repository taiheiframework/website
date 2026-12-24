# CLAUDE.md

Guidance for Claude Code in this repository: **taihei.dev**, the website of the Taihei Framework.
A plain Hugo site with no theme, no JavaScript, no cookies and nothing loaded from other sites. Part
of the Taihei Framework; the family's rules come from the parent folder's `CLAUDE.md` when this
repo is checked out next to the other Taihei repositories.

## Commands

```bash
make validate   # fetch the pinned Hugo into .tools/ (SHA-256 checked), build into public/,
                # check links, styles and, in Chromium, every page at four widths
make golden     # take the pictures in pictures/ again
make examples   # compile and run the published samples with Mill and sbt (Java, Maven Central)
make build      # the build alone
make serve      # preview on http://localhost:1313
```

`make validate` needs only `curl`, `sha256sum`, `python3`, `make` and Chromium, and no credentials.
On a platform without a pinned Hugo checksum, install the same Hugo version and run
`make HUGO=hugo validate`.

## Rules

- **A push to `main` does not deploy the site while GitHub CI is off** for the organisation.
  A developer pushes `main` after a green `make validate` on the workstation and the merge gate.
  When CI is on, `.github/workflows/pages.yml` runs `make validate` on every push to `main` and
  every pull request, and deploys `public/` to GitHub Pages on a push to `main`.
- **The repository is private, the site is public.** Nothing internal goes in a page, a commit or a
  file: no client names, internal URLs, hosts, page ids or credentials, and no private repository or
  host.
- A color, a type size, a spacing or a radius in `assets/site.css` is a token of `:root`: use one that
  is there before adding one. No inline styles in a page.
- A change to what a page looks like comes with `make golden`: look at the pictures and commit them.
- `public/`, `resources/`, `.tools/` and `reviews/` are build output or local notes and are
  gitignored; never stage them.
- A change to the site that documents a library follows that library's released API; code samples
  compile against the released version.
- Work is tracked in Jira project TAIHEI; commits are `TAIHEI-12: subject` with a body that
  explains the change to a reader without access to the ticket.
