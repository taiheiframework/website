"""Checks the internal links of the built site: every href, src and CSS url() that points into the
site must name a file that exists, and a #fragment must name an id on the page it points to.
Links to other sites are not fetched; the check runs offline.

    python3 -I scripts/check-links.py public
"""
import os, re, sys
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

SITE = "https://taihei.dev/"
EXTERNAL = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^//")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.ids.update(v for k, v in attrs if k in ("id", "name") and v)
        self.links.extend(a[k] for k in ("href", "src") if a.get(k))
        self.links.extend(c.split()[0] for c in (a.get("srcset") or "").split(",") if c.strip())


def file_for(root, path):
    local = os.path.join(root, unquote(path).lstrip("/"))
    return os.path.join(local, "index.html") if path.endswith("/") or os.path.isdir(local) else local


def page_url(root, file):
    rel = os.path.relpath(file, root).replace(os.sep, "/")
    return urljoin(SITE, rel[: -len("index.html")] if rel.endswith("index.html") else rel)


def main(root):
    pages, css = {}, {}
    for dirpath, _, names in os.walk(root):
        for n in names:
            f = os.path.join(dirpath, n)
            if n.endswith(".html"):
                p = Page()
                p.feed(open(f, encoding="utf-8").read())
                pages[f] = p
            elif n.endswith(".css"):
                css[f] = re.findall(r"url\(\s*['\"]?([^'\")]+)", open(f, encoding="utf-8").read())

    sources = [(f, p.links) for f, p in pages.items()] + list(css.items())
    broken = []
    for f, links in sources:
        for link in links:
            if EXTERNAL.match(link) and not link.startswith(SITE):
                continue
            target = urlsplit(urljoin(page_url(root, f), link))
            tf = file_for(root, target.path)
            if not os.path.isfile(tf):
                broken.append(f"{f}: {link} (no {os.path.relpath(tf, root)})")
            elif target.fragment and tf.endswith(".html") and target.fragment not in pages[tf].ids:
                broken.append(f"{f}: {link} (no id {target.fragment!r})")

    if not pages:
        sys.exit(f"no pages under {root}")
    print("\n".join(broken) or f"{len(pages)} pages, {sum(len(l) for _, l in sources)} links: no broken internal link")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "public")
