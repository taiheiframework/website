"""Tests of check-styles.py: what it refuses, and what it lets through.

    python3 -I scripts/test-check-styles.py
"""
import os, runpy, unittest

styles = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check-styles.py"))
check_css, check_html = styles["check_css"], styles["check_html"]


class CheckStyles(unittest.TestCase):
    def test_refuses_a_loose_declaration(self):
        for declaration in (
            "color: #fff", "color: red", "background: rgb(0 0 0)", "border: 1px solid tan",
            "font-size: 1rem", "font: 400 1rem/1.5 serif", "margin: 0 auto 2rem", "padding-block: 3px",
            "gap: 1em", "border-radius: 50%", "letter-spacing: .1em", "margin: -1rem",
            "accent-color: red", "column-rule: 1px solid red",
            "font-size: small", "font-size: XX-Large", "font: italic larger serif",
        ):
            with self.subTest(declaration):
                self.assertEqual(len(check_css("a { %s; }" % declaration)), 1)

    def test_reads_inside_a_media_query(self):
        self.assertEqual(len(check_css("@media print { a { color: #000 } }")), 1)

    def test_refuses_a_declaration_beside_a_nested_rule(self):
        self.assertEqual(len(check_css(".a { color: #f00; .b { margin: 0 } }")), 1)
        self.assertEqual(len(check_css(".a { .b { margin: 0 } color: #f00; }")), 1)

    def test_allows_tokens_and_what_is_no_color_or_spacing(self):
        self.assertEqual(check_css("""
            :root { --ink: #251A06; --space: 1rem; }
            /* color: red */
            a { color: var(--ink); margin: 0 auto var(--space); border: 1px solid var(--ink); width: 3rem;
                background: url("data:image/svg+xml;x,%23251A06"); }"""), [])

    def test_refuses_an_unknown_and_an_unused_token(self):
        self.assertEqual(len(check_css(":root { --a: 1rem; } a { margin: var(--b); }")), 2)

    def test_refuses_an_inline_style(self):
        self.assertEqual(len(check_html('<p style="margin: 0">x</p><style>p {}</style>')), 2)
        self.assertEqual(check_html("<p>style=percent</p>"), [])


if __name__ == "__main__":
    unittest.main()
