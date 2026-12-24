"""Opens every page of the built site in headless Chromium at four widths. A page fails when axe-core
finds a violation of WCAG 2.2 level A or AA, or when it scrolls sideways. Before that it opens a page
with a planted fault of each kind, which must be found. With a third argument it also writes a
picture of each page at each width into that folder, replacing the pictures there.

    python3 -I scripts/check-pages.py public .tools/axe-core-4.14.0.jar [pictures]

Chromium is driven over its debugging pipe, so nothing but Python and the browser is needed.
"""
import base64, functools, glob, http.server, json, os, select, shutil, subprocess, sys, tempfile, threading, zipfile

# Chrome first: Ubuntu lets the installed Chrome start its sandbox, and may refuse an unpacked Chromium.
BROWSERS = ("google-chrome", "chromium", "chromium-browser")
WIDTHS = (320, 768, 1024, 1440)
HEIGHT = 800
MAX_PICTURE_HEIGHT = 4000  # CSS pixels: the guide is far longer, and repeats the same parts
TIMEOUT = 60  # seconds the browser may be silent

# The rules are asked for by name: asked for by level, axe-core silently leaves out the ones it marks
# experimental. The two that are off it has withdrawn, marking them deprecated.
CHECK = """(async () => {
  const off = ["aria-roledescription", "audio-caption"];
  const levels = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22a", "wcag22aa"];
  const values = axe.getRules(levels).map(r => r.ruleId).filter(r => !off.includes(r));
  const { violations } = await axe.run(document, { runOnly: { type: "rule", values }, resultTypes: ["violations"] });
  const found = violations.flatMap(v => v.nodes.map(n => v.id + ": " + v.help + ": " + n.html.slice(0, 200)));
  const wide = document.documentElement.scrollWidth;
  return wide > innerWidth ? [...found, "sideways: the page is " + wide + "px wide"] : found;
})()"""
PLANTED = "<!doctype html><html lang='en'><title>Planted</title><img src='/x.png'><div style='width: 3000px'>x</div>"


class Browser:
    """One page of a headless Chromium, over the DevTools protocol on file descriptors 3 and 4."""

    def __init__(self, executable, profile):
        read_commands, self.commands = os.pipe()
        self.answers, write_answers = os.pipe()
        self.log = tempfile.TemporaryFile()  # shown only when the browser stops: it always complains a little
        self.process = subprocess.Popen(
            ["sh", "-c", f'exec "$@" 3<&{read_commands} 4>&{write_answers}', "sh", executable, "--headless",
             "--remote-debugging-pipe", f"--user-data-dir={profile}", "--no-first-run", "--hide-scrollbars",
             "--disable-background-networking", "about:blank"],
            pass_fds=(read_commands, write_answers), stderr=self.log)
        os.close(read_commands)
        os.close(write_answers)
        self.buffer, self.last, self.session = b"", 0, None

    def attach(self):
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.call("Page.enable")

    def stopped(self):
        self.log.seek(0)
        said = self.log.read().decode(errors="replace")
        sys.exit(f"{self.process.args[4]} stopped or gave no answer. It said:\n{said}")

    def read(self):
        while b"\0" not in self.buffer:
            ready, _, _ = select.select([self.answers], [], [], TIMEOUT)
            chunk = os.read(self.answers, 1 << 16) if ready else b""
            if not chunk:
                self.stopped()
            self.buffer += chunk
        message, _, self.buffer = self.buffer.partition(b"\0")
        return json.loads(message)

    def call(self, method, until=None, **params):
        """The result of `method`, once it has answered and the event `until` has come."""
        self.last += 1
        message = {"id": self.last, "method": method, "params": params}
        if self.session:
            message["sessionId"] = self.session
        try:
            os.write(self.commands, json.dumps(message).encode() + b"\0")
        except BrokenPipeError:
            self.stopped()
        result = None
        while result is None or until:
            answer = self.read()
            if answer.get("id") == self.last:
                if "error" in answer or "errorText" in answer["result"]:
                    sys.exit(f"{method}: {answer}")
                result = answer["result"]
            elif answer.get("method") == until:
                until = None
        return result

    def evaluate(self, script):
        answer = self.call("Runtime.evaluate", expression=script, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in answer:
            sys.exit(f"a script failed in the page: {answer['exceptionDetails']}")
        return answer["result"].get("value")

    def open(self, url, width):
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=HEIGHT, deviceScaleFactor=1, mobile=False)
        self.call("Page.navigate", until="Page.loadEventFired", url=url)
        self.evaluate("document.fonts.ready.then(() => null)")

    def picture(self, width):
        height = min(self.evaluate("document.documentElement.scrollHeight"), MAX_PICTURE_HEIGHT)
        clip = {"x": 0, "y": 0, "width": width, "height": height, "scale": 1}
        return base64.b64decode(
            self.call("Page.captureScreenshot", format="png", clip=clip, captureBeyondViewport=True)["data"])

    def close(self):
        self.process.kill()
        self.process.wait()
        self.log.close()


class Site(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/planted":
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PLANTED.encode())

    def log_message(self, *_):
        pass


def check(browser, origin, axe, pages, pictures):
    def faults(path, width):
        browser.open(origin + path, width)
        browser.evaluate(axe)
        return browser.evaluate(CHECK)

    planted = {fault.split(":")[0] for fault in faults("/planted", WIDTHS[0])}
    if planted != {"image-alt", "sideways"}:
        sys.exit(f"the planted faults are image-alt and sideways, found: {sorted(planted)}")

    problems = []
    for page in pages:
        for width in WIDTHS:
            problems += [f"{page} at {width}px: {fault}" for fault in faults("/" + page, width)]
            if pictures:
                name = page.removesuffix(".html").removesuffix("/index").replace("/", "-")
                with open(os.path.join(pictures, f"{name}-{width}.png"), "wb") as f:
                    f.write(browser.picture(width))
    return problems


def main(root, axe_jar, pictures=None):
    executable = next(filter(None, map(shutil.which, BROWSERS)), None)
    if not executable:
        sys.exit(f"the pages are checked in a browser: install one of {', '.join(BROWSERS)}")
    pages = sorted(glob.glob("**/*.html", root_dir=root, recursive=True))
    if not pages:
        sys.exit(f"no pages under {root}")
    with zipfile.ZipFile(axe_jar) as jar:
        axe = jar.read(next(n for n in jar.namelist() if n.endswith("/axe.min.js"))).decode()
    if pictures:
        os.makedirs(pictures, exist_ok=True)
        for old in glob.glob(os.path.join(glob.escape(pictures), "*.png")):
            os.remove(old)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser = Browser(executable, profile)
        try:
            browser.attach()
            handler = functools.partial(Site, directory=root)
            with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                problems = check(browser, f"http://127.0.0.1:{server.server_port}", axe, pages, pictures)
                server.shutdown()
        finally:
            browser.close()
    print("\n".join(problems) or f"{len(pages)} pages at {len(WIDTHS)} widths: no WCAG 2.2 AA violation found")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
