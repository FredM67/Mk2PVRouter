"""Build the HTML docs where `make html` cannot run, and compare the warnings with a base branch.

The full build needs WeasyPrint's GTK libraries (imported by conf.py for the PDF builder) and
the drawio desktop app; a Windows machine often has neither. This script builds the HTML with
both left out (a stub `weasyprint` module, the `sphinx_simplepdf` and `sphinxcontrib.drawio`
extensions removed), once for the working tree and once for <base> in a temporary git worktree,
and prints the warnings that the working tree adds or removes. Warnings that only come from the
environment (missing images, drawio, graphviz, configurators of empty submodules) are ignored.

Usage: <python with requirements.txt> build_check.py [--base REF] [--no-base] [--keep DIR]
  --base REF   branch to compare with (default origin/dev; origin/main for a fix to main)
  --no-base    only build the working tree and list its warnings
  --keep DIR   write the working tree's HTML to DIR (to open a page), instead of a temp dir
Exit status: 0 no new warning, 1 new warnings, 2 a build failed.
"""
import argparse
import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                           check=True).stdout.strip())
LEFT_OUT = {"sphinx_simplepdf", "sphinxcontrib.drawio"}
ENVIRONMENT = re.compile(r"image file not readable|drawio|dot command|graphviz|submodule too old|"
                         r"configurator|Unknown directive type|dependency_not_found", re.I)
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def extensions(content):
    tree = ast.parse((content / "conf.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "extensions" for t in node.targets):
            return [e for e in ast.literal_eval(node.value) if e not in LEFT_OUT]
    raise SystemExit("no literal `extensions = [...]` in conf.py")


def build(content, out, stub):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(stub), os.environ.get("PYTHONPATH")])))
    cmd = [sys.executable, "-m", "sphinx", "-b", "html", "-j", "auto", "-q",
           "-D", "extensions=" + ",".join(extensions(content)), str(content), str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    warnings = set()
    for line in ANSI.sub("", r.stderr).splitlines():
        if not re.search(r"WARNING|ERROR|CRITICAL", line) or ENVIRONMENT.search(line):
            continue
        line = re.sub(r"^.*?[\\/]content[\\/]", "", line)       # path relative to content/
        warnings.add(re.sub(r":\d+:", ":", line).replace("\\", "/"))  # no line numbers
    if r.returncode:
        print(f"BUILD FAILED ({content}):\n" + "\n".join(r.stderr.splitlines()[-15:]))
    return r.returncode, warnings


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", default="origin/dev")
    p.add_argument("--no-base", action="store_true")
    p.add_argument("--keep")
    a = p.parse_args()
    try:
        import sphinx  # noqa: F401
    except ImportError:
        raise SystemExit(f"{sys.executable} has no Sphinx: pip install -r requirements.txt in a venv")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "stub" / "weasyprint").mkdir(parents=True)
        (tmp / "stub" / "weasyprint" / "__init__.py").write_text(
            "class HTML:\n    def __init__(self, *a, **k): pass\nclass CSS(HTML): pass\n")
        code, mine = build(ROOT / "content", Path(a.keep) if a.keep else tmp / "html", tmp / "stub")
        if a.no_base:
            print("\n".join(sorted(mine)) or "no warning")
            print(f"{len(mine)} warning(s), environment ones left out")
            return 2 if code else 0

        base = tmp / "base"
        subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "-q", "--detach", str(base), a.base], check=True)
        try:
            base_code, theirs = build(base / "content", tmp / "base-html", tmp / "stub")
        finally:
            subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(base)], check=True)

    new, gone = sorted(mine - theirs), sorted(theirs - mine)
    for w in new:
        print(f"NEW   {w}")
    for w in gone:
        print(f"FIXED {w}")
    print(f"{len(mine)} warning(s) here, {len(theirs)} on {a.base}: {len(new)} new, {len(gone)} fixed "
          f"(environment ones left out)")
    if code or base_code:
        return 2
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
