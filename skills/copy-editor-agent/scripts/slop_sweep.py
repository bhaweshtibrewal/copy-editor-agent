#!/usr/bin/env python3
"""Copy Editor Agent: find stock AI phrasing in drafts and fix only what you approve.

  python3 slop_sweep.py scan drafts/*.md                       list every hit with a suggestion (default)
  python3 slop_sweep.py scan posts.csv --text-col body --status-col status
  python3 slop_sweep.py scan drafts/ --rules my-rules.txt --fail   exit 1 when anything is found (for CI)
  python3 slop_sweep.py apply drafts/post.md                   dry run: show the diff, write nothing
  python3 slop_sweep.py apply drafts/post.md --write           write it (backup first, compare-and-set)
  python3 slop_sweep.py style drafts/                          flag-only style pass: doubled words, mixed spellings,
                                                               mixed date formats, numerals under 10, long sentences

Rules file: one rule per line. `phrase => replacement` fixes, a bare `phrase` only flags, `re:` starts a regex.
Lines starting with # are comments. Matching ignores case. Anything marked published, posted or live is skipped:
Markdown front matter `status:` or a CSV status column. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import io
import pathlib
import re
import sys

DASH = chr(0x2014)  # the long dash, written as a code point so this file holds none
DEFAULT_RULES = f"""
# fixable: plain words exist
utilize => use
utilise => use
leverage => use
in order to => to
a myriad of => many
it is important to note that =>
it's worth noting that =>
it goes without saying that =>
needless to say =>
at the end of the day =>
# flag only: needs a human rewrite
delve
let's dive in
in today's fast-paced world
ever-evolving landscape
game-changer
game changer
unlock the power of
harness the power of
embark on a journey
a testament to
navigate the complexities
seamless
cutting-edge
revolutionize
elevate your
supercharge
in conclusion
to wrap things up
this underscores
this highlights the importance
takes it to the next level
moves the needle
in the realm of
a perfect storm
best-in-class
world-class
unparalleled
let me walk you through
here's the thing
re:\\bnot (?:just|only) [^.,;]{{1,40}}, (?:it'?s|but)\\b
re:{DASH}
"""
SKIP_WORDS = ("published", "posted", "live", "sent")
TEXT_EXT = {".md", ".markdown", ".txt", ".mdx"}


def parse_rules(text: str) -> list[tuple[re.Pattern, str | None, str]]:
    rules = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fix = None
        if "=>" in line:
            line, fix = (p.strip() for p in line.split("=>", 1))
        if line.startswith("re:"):
            pat = re.compile(line[3:], re.I)
        else:
            pat = re.compile(r"(?<!\w)" + re.escape(line) + r"(?!\w)", re.I)
        rules.append((pat, fix, line))
    return rules


def is_published(text: str) -> bool:
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        return False
    st = re.search(r"^status:\s*(.+)$", m.group(1), re.M | re.I)
    return bool(st and any(w in st.group(1).lower() for w in SKIP_WORDS))


def find(text: str, rules) -> list[dict]:
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for pat, fix, label in rules:
            for m in pat.finditer(line):
                hits.append({"line": n, "col": m.start() + 1, "match": m.group(0), "rule": label,
                             "fix": fix if fix is not None else None})
    return hits


def match_case(src: str, rep: str) -> str:
    return rep[:1].upper() + rep[1:] if rep and src[:1].isupper() else rep


def fix_text(text: str, rules) -> str:
    """Apply only rules that carry a fix. Nothing else in the text is touched."""
    for pat, fix, _ in rules:
        if fix is None:
            continue
        if fix:
            text = pat.sub(lambda m: match_case(m.group(0), fix), text)
            continue
        # An empty fix deletes the phrase and the spaces after it. If the phrase opened a
        # sentence (capital first letter), the word that now opens it gets the capital.
        gone = re.compile(pat.pattern + r"[ \t]*", pat.flags)
        parts, pos = [], 0
        for m in gone.finditer(text):
            parts.append(text[pos:m.start()])
            pos = m.end()
            if text[:m.start()].endswith(", ") and text[pos:pos + 1] == ",":
                pos += 1  # "x, filler, y" becomes "x, y"
                while pos < len(text) and text[pos] in " \t":
                    pos += 1
            if m.group(0)[:1].isupper() and pos < len(text):
                parts.append(text[pos].upper())
                pos += 1
        parts.append(text[pos:])
        text = "".join(parts)
    return text


def sha(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def write_checked(path: pathlib.Path, expected_hash: str, new: str) -> pathlib.Path:
    """Compare-and-set: refuse if the file changed since it was read. Back up first, verify after."""
    current = path.read_text(encoding="utf-8")
    if sha(current) != expected_hash:
        raise RuntimeError(f"{path}: changed since it was read; nothing written. Scan again.")
    backup = path.with_name(path.name + ".bak")
    n = 2
    while backup.exists():
        backup = path.with_name(f"{path.name}.bak{n}")
        n += 1
    backup.write_text(current, encoding="utf-8")
    path.write_text(new, encoding="utf-8")
    if path.read_text(encoding="utf-8") != new:
        raise RuntimeError(f"{path}: read-back did not match what was written; restore from {backup.name}")
    return backup


def csv_rows(text: str, text_col: str, status_col: str | None):
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if text_col not in (reader.fieldnames or []):
        raise SystemExit(f"column {text_col!r} not found")
    return reader.fieldnames, rows


def skipped_row(row, status_col):
    return bool(status_col and any(w in (row.get(status_col) or "").lower() for w in SKIP_WORDS))


def expand(paths):
    for p in map(pathlib.Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.suffix.lower() in TEXT_EXT | {".csv"})
        else:
            yield p


def scan(paths, rules, text_col="text", status_col=None, out=sys.stdout) -> int:
    total = 0
    for path in expand(paths):
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".csv":
            _, rows = csv_rows(text, text_col, status_col)
            for i, row in enumerate(rows, 2):
                if skipped_row(row, status_col):
                    continue
                for h in find(row[text_col] or "", rules):
                    total += 1
                    print(f"{path}:row {i}: {h['match']!r} -> {h['fix'] if h['fix'] is not None else 'rewrite by hand'}", file=out)
            continue
        if is_published(text):
            print(f"{path}: published, skipped", file=out)
            continue
        for h in find(text, rules):
            total += 1
            print(f"{path}:{h['line']}:{h['col']}: {h['match']!r} -> {h['fix'] if h['fix'] is not None else 'rewrite by hand'}", file=out)
    print(f"{total} hit(s)", file=out)
    return total


def apply(path: pathlib.Path, rules, write=False, text_col="text", status_col=None, out=sys.stdout) -> bool:
    text = path.read_text(encoding="utf-8")
    h = sha(text)
    if path.suffix.lower() == ".csv":
        fields, rows = csv_rows(text, text_col, status_col)
        for row in rows:
            if not skipped_row(row, status_col):
                row[text_col] = fix_text(row[text_col] or "", rules)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        new = buf.getvalue()
    else:
        if is_published(text):
            print(f"{path}: published, never rewritten", file=out)
            return False
        new = fix_text(text, rules)
    if new == text:
        print(f"{path}: nothing to fix automatically", file=out)
        return False
    diff = difflib.unified_diff(text.splitlines(), new.splitlines(), str(path), str(path) + " (fixed)", lineterm="", n=0)
    for row in diff:
        print(row, file=out)
    if not write:
        print("dry run: add --write to save (a .bak copy is kept)", file=out)
        return False
    backup = write_checked(path, h, new)
    print(f"{path}: written and verified; backup {backup.name}", file=out)
    return True


# ---- style: flag-only consistency checks -------------------------------------------------------------------------

VARIANT_PAIRS = [("colour", "color"), ("organise", "organize"), ("organisation", "organization"),
                 ("analyse", "analyze"), ("licence", "license"), ("centre", "center"), ("behaviour", "behavior"),
                 ("favourite", "favorite"), ("cancelled", "canceled"), ("catalogue", "catalog")]
NUMBER_WORDS = "one two three four five six seven eight nine".split()
DATE_FORMS = {
    "ISO (2026-01-31)": re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    "slashes (31/01/2026)": re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
    "day month (31 January 2026)": re.compile(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b"),
    "month day (January 31, 2026)": re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, \d{4}\b"),
}


def style_texts(paths, text_col="text", status_col=None):
    """Yield (label, text) for every unpublished file or CSV row."""
    for path in expand(paths):
        raw = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".csv":
            for i, row in enumerate(csv.DictReader(io.StringIO(raw)), 2):
                if status_col and re.search(r"\b(published|posted|live|sent)\b", row.get(status_col, ""), re.I):
                    continue
                yield f"{path}:row{i}", row.get(text_col, "")
        elif not is_published(raw):
            yield str(path), raw


SERIAL_COMMA = re.compile(r"\b[\w'-]+(?: [\w'-]+){0,3}, [\w'-]+(?: [\w'-]+){0,3}, (?:and|or) \w+", re.I)
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
MINOR_WORDS = set("a an and as at but by for from in into nor of on or per the to vs via with".split())


def title_case(heading: str) -> bool:
    """True when every word after the first starts with a capital, ignoring short joining words."""
    words = [w for w in re.findall(r"[A-Za-z][\w'-]*", heading)]
    rest = [w for w in words[1:] if w.lower() not in MINOR_WORDS]
    return len(rest) >= 2 and all(w[0].isupper() and not w.isupper() for w in rest)


def style_check(items, max_words=30, numbers="words-under-10", serial_comma="flag", headings="sentence"):
    """Return flag-only findings as (label, kind, detail). Nothing is ever rewritten by this check."""
    found, spellings, dates = [], {}, {}
    for label, text in items:
        for n, line in enumerate(text.splitlines(), 1):
            if serial_comma == "flag":
                for m in SERIAL_COMMA.finditer(line):
                    found.append((f"{label}:{n}", "comma before final and/or", m.group(0)))
            h = HEADING.match(line)
            if headings == "sentence" and h and title_case(h.group(1)):
                found.append((f"{label}:{n}", "title case heading", f"{h.group(1)} (style sheet: sentence case)"))
            for m in re.finditer(r"\b(\w+)\s+\1\b", line, re.I):
                if not m.group(1).isdigit():
                    found.append((f"{label}:{n}", "doubled word", m.group(0)))
            if numbers == "words-under-10":
                for m in re.finditer(r"(?<![\w.,/:-])([1-9])(?![\w.,/:%-])", line):
                    found.append((f"{label}:{n}", "numeral under 10", f"{m.group(1)} (style sheet: write '{NUMBER_WORDS[int(m.group(1)) - 1]}')"))
        for sent in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)):
            words = len(sent.split())
            if words > max_words:
                found.append((label, "long sentence", f"{words} words: {sent[:60]}..."))
        low = text.lower()
        for a, b in VARIANT_PAIRS:
            for w in (a, b):
                if re.search(rf"\b{w}\b", low):
                    spellings.setdefault((a, b), set()).add(w)
        for w in re.findall(r"\b[a-z]+-[a-z]+\b", low):
            spellings.setdefault((w, w.replace("-", "")), set()).add(w)
        for w in re.findall(r"\b[a-z]{4,}\b", low):
            for key in list(spellings):
                if key[1] == w and key[0] != w and "-" in key[0]:
                    spellings[key].add(w)
        for form, rx in DATE_FORMS.items():
            if rx.search(text):
                dates.setdefault(form, []).append(label)
    for pair, seen in spellings.items():
        if len(seen) > 1:
            found.append(("file set", "inconsistent spelling", " vs ".join(sorted(seen))))
    if len(dates) > 1:
        found.append(("file set", "mixed date formats", "; ".join(f"{k} in {len(v)} file(s)" for k, v in dates.items())))
    return found


def style(paths, text_col="text", status_col=None, max_words=30, numbers="words-under-10", out=sys.stdout,
          serial_comma="flag", headings="sentence") -> int:
    found = style_check(style_texts(paths, text_col, status_col), max_words, numbers, serial_comma, headings)
    for where, kind, detail in found:
        print(f"{where}: {kind}: {detail}", file=out)
    print(f"{len(found)} style flag(s). Flag only: fix by hand against the style sheet.", file=out)
    return len(found)


MEMBER = "copy-editor-agent"


def load_profile(path, member=MEMBER):
    """Key: value facts from the crew profile and this member's file beside it (.crew/<member>.md).

    A missing folder or file gives an empty dict, so the script runs the same with no .crew/ at all.
    Only plain keys are read; secrets never belong in these files.
    """
    import os
    import re
    facts = {}
    if not path:
        return facts
    folder = os.path.dirname(os.path.abspath(path))
    for p in (path, os.path.join(folder, member + ".md")):
        try:
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    m = re.match(r"^([a-z][a-z0-9_]*):[ \t]*(.*?)\s*$", line)
                    if m and m.group(2):
                        facts[m.group(1)] = m.group(2)
        except (OSError, UnicodeDecodeError):
            continue
    return facts


def _choice(*allowed):
    """A cast that accepts one of the allowed words (the first word of the value, any case)."""
    def cast(value):
        word = str(value).split()[0].lower() if str(value).split() else ""
        if word not in allowed:
            raise ValueError(value)
        return word
    return cast


def _pick(cli, facts, key, cast, default):
    """Command-line value first, then the profile key, then the built-in default."""
    if cli is not None:
        return cli
    try:
        return cast(facts[key])
    except (KeyError, ValueError, TypeError):
        return default


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("scan", "apply", "style"))
    p.add_argument("paths", nargs="+")
    p.add_argument("--rules", help="extra rules file, added to the defaults")
    p.add_argument("--only-rules", action="store_true", help="use only --rules, not the defaults")
    p.add_argument("--text-col", default="text")
    p.add_argument("--status-col")
    p.add_argument("--write", action="store_true", help="apply: actually save the fixes")
    p.add_argument("--fail", action="store_true", help="scan or style: exit 1 when there is any hit")
    p.add_argument("--max-words", type=int, default=30, help="style: flag sentences longer than this")
    p.add_argument("--numbers", choices=("words-under-10", "off"), default="words-under-10",
                   help="style: the numbers rule from your style sheet")
    p.add_argument("--serial-comma", choices=("flag", "off"), default=None,
                   help="style: flag a comma before the final and/or in a list (off if your house uses it)")
    p.add_argument("--headings", choices=("sentence", "off"), default="sentence",
                   help="style: flag Markdown headings in title case")
    p.add_argument("--profile", default=".crew/profile.md", help="crew profile with project facts (default .crew/profile.md; a missing file is fine)")
    a = p.parse_args(argv)
    facts = load_profile(a.profile)
    a.serial_comma = _pick(a.serial_comma, facts, "serial_comma", _choice("flag", "off"), "flag")
    if not a.rules and facts.get("rules_file") and pathlib.Path(facts["rules_file"]).is_file():
        a.rules = facts["rules_file"]
    text = "" if a.only_rules else DEFAULT_RULES
    if a.rules:
        text += "\n" + pathlib.Path(a.rules).read_text(encoding="utf-8")
    rules = parse_rules(text)
    if _pick(None, facts, "long_dash", _choice("flag", "allow"), "flag") == "allow":
        rules = [r for r in rules if not r[2].startswith("re:" + DASH)]
    if a.cmd == "style":
        n = style(a.paths, a.text_col, a.status_col, a.max_words, a.numbers, serial_comma=a.serial_comma,
                  headings=a.headings)
        return 1 if a.fail and n else 0
    if a.cmd == "scan":
        n = scan(a.paths, rules, a.text_col, a.status_col)
        return 1 if a.fail and n else 0
    for path in expand(a.paths):
        apply(path, rules, a.write, a.text_col, a.status_col)
    return 0


if __name__ == "__main__":
    sys.exit(main())
