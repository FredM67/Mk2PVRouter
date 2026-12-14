"""Which documentation pages a firmware change touches, and which firmware names they cite
that no longer exist.

Usage:
  python firmware_impact.py <content dir> <firmware repo> <old ref> <new ref>
      For the range old..new of one firmware (1-phase or 3-phase submodule, or a checkout):
      CHANGED  a name defined, removed or whose line changed in the range (#define, constexpr,
               enum member, config/calibration setting, serial message, file name) -> the doc
               lines that cite it
      GONE     a name the docs cite that existed at <old ref> and no longer exists at <new ref>
  python firmware_impact.py <content dir> --stale <repo>[@ref] [<repo>[@ref] ...]
      Every ``UPPER_CASE`` name and *.h/*.cpp/*.ino file name cited in the docs that exists in
      none of the given firmwares (ref: HEAD, the pinned commit, by default; origin/dev for the
      dev documentation). Give both firmwares, or a name of the other one shows up.

Reads the firmware through git (git diff, git grep, git ls-tree): the working tree of the
submodule does not matter, run `git -C <repo> fetch origin` first. Standard library only.
"""
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

SOURCE = re.compile(r"\.(h|hpp|cpp|ino)$")
# Files whose name the docs may cite: sources and build files, not Markdown
CITABLE = re.compile(r"\.(h|hpp|cpp|ino|ini|py)$")
# Not documentation material: firmware tests, its docs, obsolete code, CI
IGNORED_DIRS = ("test/", "tests/", "docs/", "obsolete/", ".github/", "analysis/")
DEFINED = [
    re.compile(r"#\s*define\s+([A-Za-z_]\w*)"),
    re.compile(r"\b(?:constexpr|const)\s+[\w:<>, ]+?\s+([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*[={(]"),
    re.compile(r"^\s*([A-Z][A-Z0-9_]{2,})\s*(?:=|,|$)"),          # enum member
    re.compile(r"\benum\s+(?:class\s+)?([A-Za-z_]\w*)"),
]
UPPER = re.compile(r"\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b")                # SOME_NAME
MESSAGE = re.compile(r'(?:print(?:ln)?|F)\s*\(\s*(?:F\s*\(\s*)?"([^"]{6,})"')
DOC_NAME = re.compile(r"``([A-Z][A-Z0-9_]{3,})``|\b([A-Za-z_][\w]*\.(?:h|hpp|cpp|ino))\b")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout


def doc_lines(content):
    for page in sorted(pathlib.Path(content).rglob("*.rst")):
        rel = page.relative_to(content).as_posix()
        for n, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            yield rel, n, line


_trees = {}


def tree(repo, ref):
    """The file names (without directory) of the tree at ref."""
    key = (str(repo), ref)
    if key not in _trees:
        _trees[key] = {p.rsplit("/", 1)[-1] for p in git(repo, "ls-tree", "-r", "--name-only", ref).splitlines()}
    return _trees[key]


def exists(repo, ref, name):
    """name is a file of the tree at ref, or a word in its sources."""
    if "." in name:
        return name in tree(repo, ref)
    r = subprocess.run(["git", "-C", str(repo), "grep", "-q", "-w", "-F", name, ref, "--"],
                       capture_output=True)
    return r.returncode == 0


def changed_names(repo, old, new):
    names, files = set(), set()
    for line in git(repo, "diff", "--name-status", "-M", old, new).splitlines():
        parts = line.split("\t")
        for path in parts[1:]:
            if not path.startswith(IGNORED_DIRS) and CITABLE.search(path):
                files.add(path.rsplit("/", 1)[-1])
    diff = git(repo, "diff", "-U0", old, new, "--", *[f":(exclude){d}" for d in IGNORED_DIRS])
    current = ""
    for line in diff.splitlines():
        if line.startswith("+++ ") or line.startswith("--- "):
            current = line[6:] if line[4:6] in ("a/", "b/") else current
            continue
        if not line[:1] in "+-" or not SOURCE.search(current):
            continue
        body = line[1:].split("//")[0]
        for pattern in DEFINED:
            names.update(m.group(1) for m in pattern.finditer(body))
        names.update(UPPER.findall(body))
        names.update(m.group(1) for m in MESSAGE.finditer(line[1:]))
    # a local variable (start, index) is not documentation material; a setting is
    # UPPER_CASE, a member has an underscore (f_powerCal), a message has a space
    keep = {n for n in names if len(n) >= 4 and (not n.islower() or "_" in n or " " in n)}
    return keep, files


def report_range(content, repo, old, new):
    names, files = changed_names(repo, old, new)
    cited = {}
    for rel, n, line in doc_lines(content):
        for name in names | files:
            if (name in line) if " " in name else re.search(rf"(?<![\w.]){re.escape(name)}(?![\w])", line):
                cited.setdefault(name, []).append(f"{rel}:{n}")
    print(f"# {repo} {old}..{new}: {len(names)} names and {len(files)} files changed, "
          f"{len(cited)} cited in the docs")
    gone = []
    for name in sorted(cited):
        if not exists(repo, new, name) and exists(repo, old, name):
            gone.append(name)
            continue
        print(f"CHANGED {name}: {', '.join(cited[name])}")
    for name in gone:
        print(f"GONE    {name}: {', '.join(cited[name])}")


def report_stale(content, targets):
    repos = []
    for t in targets:
        repo, _, ref = t.partition("@")
        repos.append((repo, ref or "HEAD"))
    seen = {}
    for rel, n, line in doc_lines(content):
        for m in DOC_NAME.finditer(line):
            seen.setdefault(m.group(1) or m.group(2), []).append(f"{rel}:{n}")
    where = ", ".join(f"{r}@{ref}" for r, ref in repos)
    print(f"# names cited in the docs and absent from {where}")
    for name in sorted(seen):
        if not any(exists(repo, ref, name) for repo, ref in repos):
            print(f"STALE   {name}: {', '.join(seen[name])}")


def main(argv):
    if len(argv) >= 3 and argv[1] == "--stale":
        report_stale(argv[0], argv[2:])
    elif len(argv) == 4:
        report_range(*argv)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
