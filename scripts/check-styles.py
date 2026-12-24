"""Refuses loose styles in the built site. In the stylesheet a color, a type size, a spacing or a
radius is a token of :root, used as var(--name); every token used is defined, and every token
defined is used. A page has no style attribute and no style element.

    python3 -I scripts/check-styles.py public
"""
import os, re, sys
from html.parser import HTMLParser

COLOR = re.compile(r"(color|.+-color|column-rule|background|border|outline|fill|stroke|box-shadow|text-shadow|text-decoration)(-|$)")
SIZE = re.compile(r"(font|font-size|letter-spacing|word-spacing|(margin|padding)(-.+)?|(row-|column-)?gap|border(-.+)?-radius)$")
SIZE_WORDS = {"xx-small", "x-small", "small", "medium", "large", "x-large", "xx-large", "xxx-large", "smaller", "larger"}
# The words a color property may hold beside its tokens; a named color is not one of them.
WORDS = {"none", "inherit", "transparent", "currentcolor", "solid", "collapse"}


def loose(prop, value):
    """Why the declaration is refused, or None."""
    rest = re.sub(r"url\((\"[^\"]*\"|'[^']*'|[^)]*)\)|var\(--[\w-]+\)|!important", " ", value).lower()
    if re.search(r"#[0-9a-f]{3,8}\b|\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix)\(", rest):
        return "a literal color"
    if SIZE.match(prop):
        literal = re.search(r"\d(%|[a-z])", rest) or SIZE_WORDS & set(re.findall(r"[\w-]+", rest))
        return "a literal size" if literal else None
    if COLOR.match(prop) and set(re.findall(r"(?<![\w.-])[a-z][a-z-]*", rest)) - WORDS:
        return "a word that is no token"
    return None


def check_css(css):
    css = re.sub(r"/\*.*?\*/", " ", css, flags=re.S)
    problems, defined = [], set()
    # Only the innermost blocks are read below, a rule inside @media like any other. A declaration
    # beside a nested rule is in none of them, so it is refused instead of passed over.
    before = [text for text in re.findall(r"([^{}]*)\{", css) if ";" in text]
    after = [text for text in re.findall(r"\}([^{}]*)(?=\}|$)", css) if text.strip()]
    problems += [f"{text.strip()} (not directly in a rule without nested rules)" for text in before + after]
    for selector, body in re.findall(r"([^{}]*)\{([^{}]*)\}", css):
        selector = selector.strip()
        for prop, value in re.findall(r"([\w-]+)\s*:\s*((?:\"[^\"]*\"|[^;\"])+)", body):
            if selector == ":root" and prop.startswith("--"):
                defined.add(prop)
            elif reason := loose(prop.lower(), value):
                problems.append(f"{selector}: {prop}: {value.strip()} ({reason})")
    used = set(re.findall(r"var\((--[\w-]+)", css))
    problems += [f"{t} is used and not defined in :root" for t in sorted(used - defined)]
    problems += [f"{t} is defined and never used" for t in sorted(defined - used)]
    return problems


class Styles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.problems = []

    def handle_starttag(self, tag, attrs):
        if tag == "style" or "style" in dict(attrs):
            self.problems.append(f"line {self.getpos()[0]}: {self.get_starttag_text()} (an inline style)")


def check_html(html):
    page = Styles()
    page.feed(html)
    return page.problems


def main(root):
    checks = {".css": check_css, ".html": check_html}
    seen, problems = set(), []
    for dirpath, _, names in os.walk(root):
        for f in (os.path.join(dirpath, n) for n in names):
            kind = os.path.splitext(f)[1]
            if kind in checks:
                seen.add(kind)
                problems += [f"{f}: {p}" for p in checks[kind](open(f, encoding="utf-8").read())]
    if seen != set(checks):
        sys.exit(f"no stylesheet or no pages under {root}")
    print("\n".join(problems) or "no loose style")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "public")
