"""Compiles and runs the published samples against Maven Central, once with Mill and once with sbt:
the getting-started sample of the Tsuji page must print the output the page shows, and the direct
dependency that the pages tell users of lorem and Mihon to add must replace the older version.
The sources and the dependency lines are read from the pages in content/.

    python3 -I scripts/check-samples.py MILL SBT_LAUNCH_JAR WORK_DIR
"""
import html, os, re, shutil, subprocess, sys

SCALA = "3.9.0"
MILL_LINE = re.compile(r'^mvn"dev\.taihei::[\w-]+:[\d.]+"', re.M)
SBT_LINE = re.compile(r'^libraryDependencies \+= "dev\.taihei" %% .*?"[\d.]+"', re.M)


def blocks(page):
    text = open(page, encoding="utf-8").read()
    return [html.unescape(b) for b in re.findall(r"<pre><code>(.*?)</code></pre>", text, re.S)]


def install_lines(page):
    install = next(b for b in blocks(page) if 'mvn"' in b)
    return MILL_LINE.findall(install), SBT_LINE.findall(install)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def run(cwd, *command):
    env = {**os.environ, "LC_ALL": "C.UTF-8"}
    done = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE, encoding="utf-8")
    if done.returncode:
        sys.exit(f"{done.stdout}\n{' '.join(command)} failed")
    return done.stdout


def expect_only(tool, classpath, jar):
    name = jar.rsplit("-", 1)[0]
    found = set(re.findall(re.escape(name) + r"-[\d.]+\.jar", classpath))
    if found != {jar}:
        sys.exit(f"{tool}: expected only {jar}, found {sorted(found)}")
    print(f"{tool}: {jar} replaces the older version")


def main(mill, sbt, work):
    mill, sbt = os.path.abspath(mill), os.path.abspath(sbt)
    shutil.rmtree(work, ignore_errors=True)

    tsuji = "content/tsuji/_index.html"
    page = blocks(tsuji)
    start = next(i for i, b in enumerate(page) if "object Shop extends" in b)
    family, dutch, german, demo, output = page[start : start + 5]

    tsuji_mill, tsuji_sbt = install_lines(tsuji)
    lorem_mill, lorem_sbt = install_lines("content/lorem.html")
    mihon = '"dev.taihei" %% "taihei-mihon" % "5.0.0"'  # the Mihon card has no dependency lines
    modules = {
        "shop": (tsuji_mill, tsuji_sbt),
        "lorem": (lorem_mill, lorem_sbt),
        "mihon": (['mvn"dev.taihei::taihei-mihon:5.0.0"', *tsuji_mill], [f"libraryDependencies += {mihon}", *tsuji_sbt]),
    }

    for tool, sources, resources in (("mill", "src", "resources"), ("sbt", "src/main/scala", "src/main/resources")):
        shop = f"{work}/{tool}/shop"
        write(f"{shop}/{sources}/Shop.scala", f"{family}\n\n{demo}\n")
        write(f"{shop}/{resources}/META-INF/taihei-tsuji/shop/nl.json", dutch)
        write(f"{shop}/{resources}/META-INF/taihei-tsuji/shop/de.json", german)

    write(f"{work}/mill/build.mill", "//| mill-jvm-version: system\npackage build\nimport mill.*, scalalib.*\n" + "".join(
        f'object {name} extends ScalaModule {{\n  def scalaVersion = "{SCALA}"\n  def mvnDeps = Seq({", ".join(deps)})\n}}\n'
        for name, (deps, _) in modules.items()))
    write(f"{work}/sbt/build.sbt", f'ThisBuild / scalaVersion := "{SCALA}"\n' + "".join(
        f"lazy val {name} = project.settings({', '.join(deps)})\n" for name, (_, deps) in modules.items()))

    def in_mill(task):
        # Mill's file is a jar behind a shell script without a #! line.
        return run(f"{work}/mill", "sh", mill, "--no-daemon", "--ticker", "false", *task)

    def in_sbt(task):
        return run(f"{work}/sbt", "java", "-Dsbt.color=false", "-Dsbt.supershell=false", "-jar", sbt, task)

    for tool, printed in (("Mill", in_mill(["shop.run"])), ("sbt", in_sbt("shop/run"))):
        if output not in printed:
            sys.exit(f"{tool}: the getting-started sample printed\n{printed}\ninstead of\n{output}")
        print(f"{tool}: the getting-started sample prints what the page shows")

    for name, jar in (("lorem", "taihei-i18n_3-4.0.4.jar"), ("mihon", "taihei-tsuji_3-5.0.4.jar")):
        expect_only("Mill", in_mill(["show", f"{name}.runClasspath"]), jar)
        expect_only("sbt", in_sbt(f"export {name}/Runtime/fullClasspath"), jar)


if __name__ == "__main__":
    main(*sys.argv[1:])
