# CLAUDE.md

Guidance for Claude Code in this repository: **taihei.dev**, the website of the Taihei Framework.
A plain Hugo site with no theme, no JavaScript, no cookies and nothing loaded from other sites. Part
of the Taihei Framework; the family's rules come from the parent folder's `CLAUDE.md` when this
repo is checked out next to the other Taihei repositories.

## Commands

```bash
make validate   # fetch the pinned Hugo into .tools/ (SHA-256 checked), build into public/,
                # check every internal link and #anchor: what CI runs
make build      # the build alone
make serve      # preview on http://localhost:1313
```

The build needs only `curl`, `python3` and `make`, and no credentials. On a platform without a
pinned Hugo checksum, install the same Hugo version and run `make HUGO=hugo validate`.

## Rules

- **A push to `main` deploys the site.** `.github/workflows/pages.yml` runs `make validate` on
  every push and pull request, and deploys `public/` to GitHub Pages on a push to `main`. Push only
  after the merge gate, and only through Jurgen's approval.
- **The repository is public.** Nothing internal goes in a page, a commit or a file: no client
  names, internal URLs, hosts, page ids or credentials, and no private repository or host.
- `public/`, `resources/`, `.tools/` and `reviews/` are build output or local notes and are
  gitignored; never stage them.
- A change to the site that documents a library follows that library's released API; code samples
  compile against the released version.
- Work is tracked in Jira project TAIHEI; commits are `TAIHEI-12: subject` with a body that
  explains the change to a reader without access to the ticket.
