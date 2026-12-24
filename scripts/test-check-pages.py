"""Test of check-pages.py: a browser that stops at its start shows why.

    python3 -I scripts/test-check-pages.py
"""
import os, runpy, tempfile, unittest

pages = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check-pages.py"))


class CheckPages(unittest.TestCase):
    def test_shows_what_a_browser_said_when_it_stops(self):
        with tempfile.TemporaryDirectory() as folder:
            executable = os.path.join(folder, "browser")
            with open(executable, "w") as f:
                f.write("#!/bin/sh\nsleep 0.2\necho 'no sandbox here' >&2\nexit 1\n")
            os.chmod(executable, 0o755)
            for gone_before_the_first_command in (False, True):
                with self.subTest(gone_before_the_first_command):
                    browser = pages["Browser"](executable, folder)
                    try:
                        if gone_before_the_first_command:
                            browser.process.wait()
                        with self.assertRaisesRegex(SystemExit, "browser stopped or gave no answer(.|\n)*no sandbox here"):
                            browser.attach()
                    finally:
                        browser.close()


if __name__ == "__main__":
    unittest.main()
