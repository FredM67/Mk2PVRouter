#!/usr/bin/env python3
"""French typography checker for the RST pages under content/.

Checks the French prose only. Code and literal blocks, inline literals,
roles, links, URLs, substitutions, directive options, comments, section
titles and tables are left out (the scope of the typography pass, #188).

Rules (see AGENTS.md, "French Language Conventions"):
  apostrophe   typographic apostrophe ’ (U+2019), not ' between two letters
  quotes       « guillemets », not "quotes"
  nbsp-punct   no-break space (U+00A0 or U+202F) before ; : ! ?
  nbsp-guill   no-break space after « and before »
  nbsp-unit    no-break space between a number and its unit (3 kW, 230 V)
  decimal      decimal comma before a unit (3,5 A, not 3.5 A)

Exceptions: silkscreen labels written with a sign (+5V, +3.3V) are left as
printed. A line can opt out with the RST comment `.. typo: ignore` on the
line just above it.

Usage: python scripts/check_typography.py [--fix] [FILES or DIRS...]  (default: content)
--fix corrects the apostrophes and the no-break spaces in place; the quotes
and the decimal points need a reader and are only reported.
Exit status 1 when something is left. Standard library only.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

NBSP = '\u00a0\u202f'  # no-break space, narrow no-break space
LETTER = r'A-Za-zÀ-ÖØ-öø-ÿŒœ'

UNITS = (
    'kWh', 'Wh', 'kW', 'MW', 'mW', 'W', 'VA', 'kVA', 'mV', 'kV', 'V',
    'mA', 'µA', 'kA', 'A', 'Hz', 'kHz', 'MHz',
    'mΩ', 'kΩ', 'MΩ', 'Ω', 'ohms?',
    'µF', 'nF', 'pF', 'mF', 'µH', 'mH',
    'mm²', 'mm', 'cm', 'm²', 'km', 'm',
    '°C', 'ms', 'µs', 'ns', 'min', 'h', 's',
    'Ko', 'Mo', 'Go', 'ko', 'kB', 'KB', 'MB', 'GB', 'bauds?', 'bps',
    'g', 'kg', 'Nm', '%',
)
UNIT = '(?:' + '|'.join(sorted(UNITS, key=len, reverse=True)) + ')'
# A number that does not belong to a reference (SMBJ7.0A, M3, ESP32), a
# silkscreen label (+5V) or a range end already handled (2–3 mm is fine)
NUMBER = rf'(?<![\w.,+/\-])\d+(?:[.,]\d+)?'

TITLE_UNDERLINE = re.compile(r'^([=\-~^"\'`#*+_.:])\1{2,}\s*$')
DIRECTIVE = re.compile(r'^(\s*)\.\.\s+([\w:-]+)::(.*)$')
EXPLICIT = re.compile(r'^(\s*)\.\.(\s|$)')
OPTION = re.compile(r'^\s*:[\w -]+:(\s|$)')
GRID = re.compile(r'^\s*[+|]')
SIMPLE_TABLE = re.compile(r'^\s*=+(\s+=+)+\s*$')
# Directives whose content is not French prose, or is a table
SKIPPED_DIRECTIVES = {
    'code-block', 'code', 'sourcecode', 'literalinclude', 'math', 'raw',
    'graphviz', 'digraph', 'graph', 'csv-table', 'list-table', 'table',
    'drawio-image', 'drawio-figure', 'image', 'figure', 'include',
    'toctree', 'only', 'highlight', 'parsed-literal', 'role', 'default-role',
}

INLINE = [
    re.compile(r'``.+?``'),                                 # inline literal
    re.compile(r':[\w:+.-]+:`[^`]*`'),                      # :role:`...`
    re.compile(r'`[^`]*`__?'),                              # `link`_
    re.compile(r'`[^`]*`(?::[\w:+.-]+:)?'),                 # `interpreted`
    re.compile(r'\|[^|\s][^|]*\|_{0,2}'),                   # |substitution|
    re.compile(r'\[[\w#*.-]+\]_'),                          # [footnote]_
    re.compile(r'\b\w+_\b'),                                # word_ reference
    re.compile(r'(?:https?|ftp|mailto|file):[^\s<>»]+'),    # URL
    re.compile(r'<[^>\s]+>'),                               # <target>
]

RULES = [
    ('apostrophe', re.compile(rf"(?<=[{LETTER}])'(?=[{LETTER}])"), 'apostrophe droite : ’'),
    ('quotes', re.compile(r'"'), 'guillemets droits : « … »'),
    # space before ; ! ? : or glued to a word; '::' and a time (12:30) are not punctuation
    ('nbsp-punct', re.compile(r'(?:(?<= )|(?<=[\w»)\]*]))[;!?](?![;!?]*\w)'), 'espace insécable avant ; ! ?'),
    ('nbsp-punct', re.compile(r'(?:(?<= )|(?<=[\w»)\]*]))(?<!:):(?![:\w/])'), 'espace insécable avant :'),
    ('nbsp-guill', re.compile(rf'«(?![{NBSP}])'), 'espace insécable après «'),
    ('nbsp-guill', re.compile(rf'(?<![{NBSP}])»'), 'espace insécable avant »'),
    ('nbsp-unit', re.compile(rf'{NUMBER}(?: ?){UNIT}(?![\w²])'), 'espace insécable entre nombre et unité'),
    ('decimal', re.compile(rf'(?<![\w.,+/\-])\d+\.\d+[{NBSP} ]?{UNIT}(?![\w²])'), 'virgule décimale'),
]


@dataclass
class Finding:
    path: Path
    line: int
    col: int
    rule: str
    message: str
    text: str

    def __str__(self) -> str:
        return f'{self.path}:{self.line}:{self.col}: [{self.rule}] {self.message}: {self.text}'


def mask_inline(line: str) -> str:
    """The line with inline markup, links and URLs replaced by 'X' (same length)."""
    for pattern in INLINE:
        line = pattern.sub(lambda m: 'X' * len(m.group(0)), line)
    return line


def indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def prose_lines(lines: list[str]):
    """Yield (index, text) of the lines that hold French prose."""
    skip_indent = None      # inside a skipped block: lines indented more than this
    literal_next = False    # the previous paragraph ended with '::'
    ignore_next = False
    n = len(lines)
    for i, raw in enumerate(lines):
        line = raw.rstrip('\n')
        stripped = line.strip()

        if skip_indent is not None:
            if not stripped or indent(line) > skip_indent:
                continue
            skip_indent = None

        if not stripped:
            if literal_next:
                # a literal block: the indented lines after the blank line
                prev = i - 1
                while prev >= 0 and not lines[prev].strip():
                    prev -= 1
                skip_indent = indent(lines[prev]) if prev >= 0 else 0
                literal_next = False
            continue

        if stripped == '.. typo: ignore':
            ignore_next = True
            continue
        if ignore_next:
            ignore_next = False
            continue

        m = DIRECTIVE.match(line)
        if m:
            name = m.group(2)
            if name in SKIPPED_DIRECTIVES or name.startswith('drawio'):
                skip_indent = len(m.group(1))
                continue
            # admonitions and the like: their title argument is prose, their
            # options are skipped below, their content is checked
            rest = m.group(3).strip()
            if rest:
                yield i, ' ' * (len(line) - len(m.group(3))) + m.group(3)
            continue
        if EXPLICIT.match(line):
            # comment, target, footnote, substitution definition
            skip_indent = indent(line)
            continue
        if OPTION.match(line) and i > 0 and lines[i - 1].strip() and (
            DIRECTIVE.match(lines[i - 1]) or OPTION.match(lines[i - 1])
        ):
            continue

        # section title (with or without overline) and its underline
        if TITLE_UNDERLINE.match(line):
            continue
        if i + 1 < n and TITLE_UNDERLINE.match(lines[i + 1].rstrip('\n')) and \
                len(lines[i + 1].strip()) >= len(stripped) and not stripped.startswith('-'):
            continue
        if GRID.match(line) or SIMPLE_TABLE.match(line):
            continue

        if stripped.endswith('::'):
            literal_next = True
            line = line[: line.rstrip().rfind('::')]
        yield i, line


FIXABLE = {'apostrophe', 'nbsp-punct', 'nbsp-guill', 'nbsp-unit'}


def edit_for(rule: str, m: re.Match, line: str) -> tuple[int, int, str] | None:
    """The edit (start, end, replacement) that fixes a finding, or None."""
    if rule == 'apostrophe':
        return m.start(), m.end(), '\u2019'
    if rule == 'nbsp-punct' or (rule == 'nbsp-guill' and m.group(0) == '»'):
        pos = m.start()             # the space goes before the character
    elif rule == 'nbsp-guill':
        pos = m.end()               # after «
    elif rule == 'nbsp-unit':
        pos = re.match(r'\d+(?:[.,]\d+)?', m.group(0)).end() + m.start()
    else:
        return None
    if rule == 'nbsp-guill' and m.group(0) == '«':
        if pos < len(line) and line[pos] == ' ':
            return pos, pos + 1, '\u00a0'
        return pos, pos, '\u00a0'
    if rule == 'nbsp-unit':
        if line[pos] == ' ':
            return pos, pos + 1, '\u00a0'
        return pos, pos, '\u00a0'
    if pos > 0 and line[pos - 1] == ' ':
        return pos - 1, pos, '\u00a0'
    return pos, pos, '\u00a0'


def check_file(path: Path, fix: bool = False) -> list[Finding]:
    """The findings of a file; with fix, the fixable ones are corrected in place
    and only the others are returned."""
    with open(path, encoding='utf-8', newline='') as f:
        raw = f.read()
    newline = '\r\n' if '\r\n' in raw else '\n'
    lines = raw.replace('\r\n', '\n').split('\n')
    findings = []
    changed = False
    for i, line in list(prose_lines(lines)):
        masked = mask_inline(line)
        edits = []
        for rule, pattern, message in RULES:
            for m in pattern.finditer(masked):
                edit = edit_for(rule, m, lines[i]) if fix and rule in FIXABLE else None
                if edit:
                    edits.append(edit)
                else:
                    findings.append(Finding(path, i + 1, m.start() + 1, rule, message, line.strip()))
        if edits:
            text = lines[i]
            for start, end, repl in sorted(set(edits), reverse=True):
                text = text[:start] + repl + text[end:]
            lines[i] = text
            changed = True
    if changed:
        path.write_text(newline.join(lines), encoding='utf-8', newline='')
    findings.sort(key=lambda f: (f.line, f.col))
    return findings


def rst_files(args: list[str]) -> list[Path]:
    files = []
    for arg in args or ['content']:
        p = Path(arg)
        if p.is_dir():
            files += sorted(p.rglob('*.rst'))
        elif p.suffix == '.rst':
            files.append(p)
    return files


def main(argv: list[str]) -> int:
    fix = '--fix' in argv
    args = [a for a in argv if a != '--fix']
    findings = [f for path in rst_files(args) for f in check_file(path, fix)]
    for f in findings:
        print(f)
    if findings:
        print(f'\n{len(findings)} problème(s) de typographie', file=sys.stderr)
    return 1 if findings else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
