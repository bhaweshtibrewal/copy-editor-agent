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
Markdown front matter `status:` or a CSV status column (--status-col, or a column named status). A phrase may wrap over a
line. apply leaves links, file names, inline code and fenced code blocks alone. Standard library only.

scan also looks for sentence patterns, such as a fake contrast, an unnamed authority or a trailing meaning clause (TELLS below,
English only, --no-tells turns them off).

It also finds the usual forms of the built-in words (leveraging, seamlessly). A rule of your own matches exactly what you wrote.

What it does not see: a phrase or pattern in another wording, a habit of another language, text in other files than .md, .markdown, .mdx, .txt and .csv, text
inside images, a link to a file outside the folder (counted, never followed) and code that is only indented (apply treats it as
text, so read the diff).
Exit codes: 0 done, 1 hits with --fail, 2 nothing could be read or a file, column or rule is wrong.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import difflib
import hashlib
import io
import pathlib
import re
import sys
import unicodedata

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
re:\\bnot (?:just|only) [^.,;]{{1,40}}, (?:it['\u2019]?s|but)\\b
re:{DASH}
"""
TEXT_EXT = {".md", ".markdown", ".txt", ".mdx"}

# The patterns of references/ai-tells-text.md that a word list misses. Flag only, English only. (name, what to do, pattern)
Q = "['\u2019]"
START = r"(?:^|(?<=[.!?]\s))"
TELLS = [
    ("fake contrast", "say only what is true", rf"\b(?:is|are|was|were)(?: not|n{Q}t) (?:just|only|merely|simply) [^.;:\n]{{1,70}}[.,;:]\s(?:it|they|this|that|we)(?:{Q}s|{Q}re| is| are| was| were)\b"),
    ("fake contrast", "say only what is true", rf"\bnot about [^.,;:\n]{{1,50}}[.,;:]\s(?:it|this|that)(?:{Q}s| is) about\b|\bnot only [^.;:\n]{{1,70}},? but(?: also)?\b"),
    ("fake contrast", "say what it has", r"\bno [^.,\n]{1,40}[.,] no [^.,\n]{1,40}[.,] just\b"),
    ("fancy verb for is", "use is or has", r"\b(?:serves|stands|functions) as (?:an?|the|our|your)\b"),
    ("unnamed authority", "name the source or cut it", r"(?<!the )(?<!our )(?<!their )(?<!these )(?<!two )(?<!three )\b(?:experts|studies|research|analysts|surveys|industry reports|many people)\s(?:agree|say|says|shows?|suggests?|believe|indicates?|confirms?|argue|ha(?:s|ve) shown)\b"),
    ("pointing back", "give the next fact instead", START + r"(?:this|these|that|it) (?:highlights?|underscores?|underlines?|showcases?|illustrates?|speaks volumes|demonstrates? (?:the|how|our)|reflects? (?:the|our|a) (?:commitment|growing|broader|importance)|shows? the (?:importance|value|power|need))\b"),
    ("trailing meaning clause", "end at the fact", r",\s(?:(?:further|thereby|thus|ultimately|truly|effectively) )?(?:highlighting|underscoring|underlining|showcasing|reflecting|emphasi[sz]ing|demonstrating|reinforcing|cementing|solidifying|fostering|empowering|paving the way|symboli[sz]ing|signall?ing|elevating|transforming|positioning|driving|marking a)\b[^.!?\n]{3,1000}[.!?]"),
    ("borrowed importance", "say what it did", r"\b(?:play(?:s|ed|ing)?) an? (?:vital|crucial|key|pivotal|critical|central|significant|essential) (?:role|part)\b|\bmark(?:s|ed)? a (?:significant|major|pivotal|new) (?:milestone|step|chapter|shift|moment|turning point)\b|\b(?:pivotal|defining|watershed) moment\b|\bnow more than ever\b"),
    ("scene setting", "start with the point", rf"\bin (?:a|an|the) (?:world|era|age) (?:where|of|that)\b|\bin today{Q}s (?:[\w-]+,? ){{0,3}}(?:world|landscape|era|age|environment|market|economy)\b"),
    ("assistant voice", "delete it", rf"\b(?:great|excellent) question\b|\bi hope this helps\b|\blet me know if you(?:{Q}d like| would like| want me)\b|\bwould you like me to\b|\bas an ai (?:language )?model\b|\bhere(?:{Q}s| is) (?:a|the|your) (?:revised|polished|refined|rewritten|updated) (?:version|draft|post|copy|text)\b|{START}(?:certainly|absolutely)!"),
    ("hype word", "one property the reader can check", r"\b(?:robust(?! (?:standard|regression|estimat))|pivotal|transformative|groundbreaking|holistic(?:ally)?|vibrant|tapestry|synerg(?:y|ies|istic)|frictionless|state-of-the-art|next-level|turbocharge[sd]?|empower(?:s|ed)?|foster(?:s|ed)|bustling|meticulously|multifaceted|ever-(?:changing|growing)|treasure trove)\b"),
    ("hype word", "name the result", r"\bunlock(?:s|ed|ing)? (?:your|new|growth|value|hidden|its|their|the (?:full|true|value|potential))\b"),
    ("word form of the list", "rewrite with a plain verb", rf"\bleverag(?:es|ing)\b|\bleveraged\b(?!\s(?:buy-?outs?|loans?|funds?|positions?|debt|companies|company|etfs?)\b)|\butili[sz](?:es|ed|ing)\b|\bthe\sutili[sz]ation of\b|\bdelv(?:es|ed|ing)\b"
     rf"|\bstreamlin(?:es|ing)\b|\bstreamlined?\b(?=\s(?:your|the|our|their|its|every|all|how|work\w*|process\w*|operations|hiring|onboarding)\b)|\brevolutioni[sz](?:e|es|ed|ing)\b"
     rf"|\bsupercharg(?:es|ed|ing)\b|\b(?:harness(?:es|ed|ing)?|unlock(?:s|ed|ing)) the (?:full )?power of\b|\bembark(?:s|ed|ing) on (?:a|an|the|your) (?:\w+ )?journey\b|\bnavigat(?:es|ed|ing) the complexit(?:y|ies)\b|\bmov(?:ed?|ing) the needle\b"
     rf"|\b(?:takes?|taking|took)(?: \w+){{1,3}} to the next level\b|\bgame-?changing\b"),
    ("word form of the list", "say what it does and add a number", r"\bseamless(?:ly|ness)\b|\beffortless(?:ly)?\b|\bempowering\b|\bcomprehensive (?:\w+ )?(?:solutions?|suites?|platforms?|approach(?:es)?|toolkits?|offerings?|range|set of (?:tools|features|services))\b"
     r"|\belevat(?:es?|ed|ing) (?:(?:the|your|their|our|its) )?(?:\w+ )?(?:experiences?|brands?|business|content|games?|strateg(?:y|ies)|performance|presence|workflows?|skills?|teams?)\b"
     r"|\bunlock(?:s|ed|ing)? (?:\w+ )?(?:insights?|opportunit(?:y|ies)|productivity|efficienc(?:y|ies)|possibilit(?:y|ies)|creativity|performance|success|revenue|savings|benefits|potential|innovation)\b"),
    ("stiff link word", "delete it or use and, but, so", START + r"(?:moreover|furthermore|additionally|in essence|ultimately|notably|importantly),"),
    ("staged pause", "say it straight", rf"\bthe (?:result|best part|catch|kicker|takeaway|secret)\?|\bhere{Q}s the (?:catch|kicker|twist)\b|\bsound familiar\?|\blet that sink in\b|\bread that again\b"),
    ("everybody opener", "name the one reader", rf"\bwhether you(?:{Q}re| are) an? [^.,;\n]{{1,50}} or an?\b"),
    ("confident fog", "say what changed and by how much", r"\bthe future of [\w ]{2,30} is (?:here|bright|now)\b|\bpossibilities are endless\b|\bonly time will tell\b|\bthe rest is history\b"),
    ("summary ending", "end on the last new fact", r"^(?:in summary|to summari[sz]e|overall|all in all|to sum up),"),
    ("label bullets", "plain sentences or a table", r"(?:^[ \t]*(?:[-*+\u2022]|\d+\.)\s+\*\*[^*\n]{1,60}(?:\*\*:|:\*\*|\.\*\*)[^\n]*(?:\n|\Z)){3,}"),
    ("placeholder left in", "fill it or cut the line", r"\[(?:your|insert|company|client|product|customer|first|last) ?[^\]\n]{0,30}\](?!\()|\blorem ipsum\b"),
]


GAP = r"(?:[ \t\u00a0]+|[ \t]*\r?\n[ \t>]*)"  # between two words: spaces or one line end, never an empty line
FILE_END = re.compile(r"\.(?:md|mdx|txt|csv|json|ya?ml|toml|html?|css|jsx?|tsx?|py|sh|png|jpe?g|gif|svg|webp|pdf)\b", re.I)
WORD = re.compile(r"[^\s()\[\]<>]+")
KEEP = re.compile(
    r"^[ \t>]*(?P<fence>`{3,}|~{3,}).*?(?:^[ \t>]*(?P=fence)[`~]*[ \t]*\r?$|\Z)"  # a fenced block
    r"|(?<!`)(?P<tick>`+)(?!`)(?:(?!\r?\n[ \t]*\r?\n).){1,5000}?(?<!`)(?P=tick)(?!`)"  # inline code
    r"|\]\([^)]{0,2000}\)|^[ \t]*\[[^\]\n]+\]:[^\n]*"  # the target of a link
    r"|(?:https?://|www\.)[^\s<>\"')\]]+"  # a web address
    r"|<[/!a-zA-Z][^<>]*>"
    r"|^(?:slug|url|permalink|canonical|image|path):[^\n]*", re.S | re.M)
PUBLISHED = re.compile(r"(?<![a-z])(?:re-?)?(?:published|posted|live|sent)(?![a-z])", re.I)


def kept_spans(text: str) -> list[tuple[int, int]]:
    """Where links, file names and code stand. No rule changes anything there."""
    names = [m.span() for m in WORD.finditer(text) if "@" in m.group(0) or "." in m.group(0) and FILE_END.search(m.group(0))]
    return [m.span() for m in KEEP.finditer(text)] + names


def inside(m, spans) -> bool:
    return any(a < m.end() and m.start() < b for a, b in spans)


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
            pat = re.compile(line[3:], re.I | re.M)
        elif not line:
            raise ValueError(f"a rule without a phrase: {raw.strip()}")
        else:
            words = [re.escape(w).replace("'", "['\u2019]").replace(r"\-", "[-\u2010\u2011]") for w in line.split()]
            pat = re.compile(r"(?<!\w)" + GAP.join(words) + r"(?!\w)", re.I | re.M)
        rules.append((pat, fix, line))
    return rules


def tell_rules():
    return [(re.compile(rx, re.I | re.M), None, f"tell: {name}: {do}") for name, do, rx in TELLS]


def is_published(text: str) -> bool:
    m = re.match(r"\ufeff?---[ \t]*\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return False
    st = re.search(r"^status:[ \t]*([^\r\n]+|(?:\r?\n(?:[ \t]+|- )[^\r\n]*)+)", m.group(1), re.M | re.I)
    return bool(st and PUBLISHED.search(st.group(1)))


def shown(text: str) -> str:
    """Text of a file for the screen: control codes and invisible characters are written out, as \\x1b."""
    return "".join(ch if ch in "\t\u200d" or unicodedata.category(ch) not in ("Cc", "Cf") else ch.encode("unicode_escape").decode() for ch in text)


def shorten(text: str, most=90) -> str:
    return text if len(text) <= most else text[:most].rstrip() + "..."


def find(text: str, rules) -> list[dict]:
    hits, spans = [], kept_spans(text)
    for order, (pat, fix, label) in enumerate(rules):
        for m in pat.finditer(text):
            if not m.group(0) or re.search(r"\n[ \t\r]*\n", m.group(0)):
                continue  # a match never runs over an empty line
            start = text.rfind("\n", 0, m.start()) + 1
            tell = label.startswith("tell: ")  # a pattern may hold a link; it only counts as kept when all of it is code or link
            kept = any(a <= m.start() and m.end() <= b for a, b in spans) if tell else inside(m, spans)
            hits.append({"line": text.count("\n", 0, m.start()) + 1, "col": m.start() - start + 1,
                         "match": shorten(re.sub(r"\s*\n[\s>]*", " ", m.group(0))) if tell else re.sub(r"\s*\n[\s>]*", " ", m.group(0)), "rule": label, "span": m.span(),
                         "fix": None if kept else fix, "kept": kept, "order": order})
    # A pattern that only repeats what the word list, or an earlier pattern, found at the same place is dropped.
    taken, once = [], []
    for h in sorted(hits, key=lambda h: h["order"]):
        if not (h["rule"].startswith("tell: ") and any(a < h["span"][1] and h["span"][0] < b for a, b in taken)):
            once.append(h)
            taken.append(h["span"])
    return sorted(once, key=lambda h: (h["line"], h["order"], h["col"]))


def advice(hit) -> str:
    if hit["kept"]:
        return "in a link or code, left alone"
    if hit["rule"].startswith("tell: "):
        return hit["rule"][6:]
    return hit["fix"] if hit["fix"] is not None else "rewrite by hand"


def match_case(src: str, rep: str) -> str:
    return rep[:1].upper() + rep[1:] if rep and src[:1].isupper() else rep


def fix_text(text: str, rules) -> str:
    """Apply only rules that carry a fix. Nothing else in the text is touched."""
    for pat, fix, _ in rules:
        if fix is None:
            continue
        spans = kept_spans(text)
        if fix:
            text = pat.sub(lambda m: m.group(0) if inside(m, spans) else match_case(m.group(0), fix), text)
            continue
        # An empty fix deletes the phrase and the spaces after it. If the phrase opened a
        # sentence (capital first letter), the word that now opens it gets the capital.
        gone = re.compile(pat.pattern + r"[ \t]*", pat.flags)
        parts, pos = [], 0
        for m in gone.finditer(text):
            if inside(m, spans):
                continue
            parts.append(text[pos:m.start()])
            pos = m.end()
            if text[:m.start()].endswith(", ") and text[pos:pos + 1] == ",":
                pos += 1  # "x, filler, y" becomes "x, y"
                while pos < len(text) and text[pos] in " \t":
                    pos += 1
            elif m.group(0)[:1].isupper() and text[pos:pos + 1] == ",":
                pos += 1  # "Filler, y" becomes "Y"
                while pos < len(text) and text[pos] in " \t":
                    pos += 1
            if text[pos:pos + 1] in tuple(",.;:!?)"):  # no space is left before a mark
                parts[-1] = parts[-1].rstrip(" \t," if text[pos] in ".;:!?" else " \t")
            if m.group(0)[:1].isupper() and pos < len(text):
                parts.append(text[pos].upper())
                pos += 1
        parts.append(text[pos:])
        text = "".join(parts)
    return text


def sha(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def load(path) -> tuple[str, str]:
    """(text, mark). Line ends stay as they are. mark is "", "utf-8" or "utf-16", so a file is written back the way it was."""
    raw = pathlib.Path(path).read_bytes()
    mark = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8" if raw[:3] == b"\xef\xbb\xbf" else ""
    text = raw.decode("utf-16" if mark == "utf-16" else "utf-8-sig")
    if "\0" in text:
        raise ValueError("not UTF-8 text")
    return text, mark


def write_checked(path: pathlib.Path, expected_hash: str, new: str) -> pathlib.Path:
    """Compare-and-set: refuse if the file changed since it was read. Back up first, verify after."""
    if path.is_symlink():
        raise RuntimeError(f"{path}: this is a link to another file; nothing written. Name the file itself.")
    current, mark = load(path)
    if sha(current) != expected_hash:
        raise RuntimeError(f"{path}: changed since it was read; nothing written. Scan again.")
    backup = path.with_name(path.name + ".bak")
    n = 2
    while backup.exists() or backup.is_symlink():
        backup = path.with_name(f"{path.name}.bak{n}")
        n += 1
    backup.write_bytes(path.read_bytes())
    path.write_bytes(new.encode("utf-16") if mark == "utf-16" else (b"\xef\xbb\xbf" if mark else b"") + new.encode("utf-8"))
    if load(path)[0] != new:
        raise RuntimeError(f"{path}: read-back did not match what was written; restore from {backup.name}")
    return backup


def csv_rows(text: str, text_col: str, status_col: str | None):
    """(columns, rows, status column). A column that was asked for and is not there stops the run."""
    reader = csv.DictReader(io.StringIO(text, newline=""))
    rows = list(reader)
    fields = reader.fieldnames or []
    if text_col not in fields:
        raise ValueError(f"column {text_col!r} not found")
    if status_col and status_col not in fields:
        raise ValueError(f"status column {status_col!r} not found: published rows could not be told apart")
    if any(None in r for r in rows):
        raise ValueError("a row has more cells than the header")
    return fields, rows, status_col or next((f for f in fields if f.strip().lower() == "status"), None)


def same_cells(old, new, fields, text_col, path):
    """Stop when a cell outside the text column would change, as with two columns of one name."""
    a, b = ([r for r in csv.reader(io.StringIO(t, newline="")) if r] for t in (old, new))
    own = len(fields) - 1 - fields[::-1].index(text_col)
    for x, y in zip(a, b):
        if any(i != own and (x[i] if i < len(x) else "") != cell for i, cell in enumerate(y)):
            raise ValueError(f"{path}: two columns have the same name, so another cell would change; nothing written")


def skipped_row(row, status_col):
    return bool(status_col and PUBLISHED.search(row.get(status_col) or ""))


def expand(paths, other=None, links=None):
    """The files to read. A link found inside a folder may lead anywhere, so it is counted and not followed."""
    for p in map(pathlib.Path, paths):
        if p.is_dir():
            for f in sorted(f for f in p.rglob("*") if f.is_file()):
                if f.is_symlink():
                    if links is not None:
                        links.append(str(f))
                elif f.suffix.lower() in TEXT_EXT | {".csv"}:
                    yield f
                elif other is not None:
                    other.append(str(f))
        else:
            yield p


class Tally:
    """What a run read and what it left out, so that a clean result never hides a file."""

    def __init__(self):
        self.checked, self.published, self.unread, self.other, self.links = 0, 0, [], [], []

    def read(self, path):
        """The text of one file, or None when it cannot be read."""
        try:
            return load(path)[0]
        except (OSError, ValueError) as exc:
            self.unread.append(f"{path} ({getattr(exc, 'strerror', None) or 'not UTF-8 text'})")
            return None

    def close(self, out):
        if not self.checked:
            print("nothing was checked", file=out)
        print(f"checked {self.checked} text(s), skipped {self.published} published", file=out)
        if self.other:
            print(f"{len(self.other)} file(s) with other endings were not read", file=out)
        self.say_links(out)
        for u in self.unread:
            print(shown(f"not read: {u}"), file=out)

    def say_links(self, out=None):
        if self.links:
            print(f"{len(self.links)} link(s) to other files were not followed: {shown(', '.join(self.links[:3]))}", file=out)

    def empty(self):
        return not self.checked and not self.published


def scan(paths, rules, text_col="text", status_col=None, out=sys.stdout, tally=None) -> int:
    total, tells, words, tally = 0, 0, 0, tally or Tally()
    for path in expand(paths, tally.other, tally.links):
        text = tally.read(path)
        if text is None:
            continue
        if path.suffix.lower() == ".csv":
            try:
                _, rows, status = csv_rows(text, text_col, status_col)
            except ValueError as exc:
                raise ValueError(f"{path}: {exc}")
            for i, row in enumerate(rows, 2):
                if skipped_row(row, status):
                    tally.published += 1
                    continue
                tally.checked += 1
                words += len((row[text_col] or "").split())
                for h in find(row[text_col] or "", rules):
                    total, tells = total + 1, tells + h["rule"].startswith("tell: ")
                    print(f"{shown(str(path))}:row {i}: {h['match']!r} -> {advice(h)}", file=out)
            continue
        if is_published(text):
            tally.published += 1
            print(f"{shown(str(path))}: published, skipped", file=out)
            continue
        tally.checked += 1
        words += len(text.split())
        for h in find(text, rules):
            total, tells = total + 1, tells + h["rule"].startswith("tell: ")
            print(f"{shown(str(path))}:{h['line']}:{h['col']}: {h['match']!r} -> {advice(h)}", file=out)
    if tally.checked:
        print(f"{total} hit(s)", file=out)
        if tells:
            print(f"{tells} of them are sentence patterns: {1000 * tells / words:.1f} per 1,000 words. Older human texts: 0.1", file=out)
    tally.close(out)
    return total


def apply(path: pathlib.Path, rules, write=False, text_col="text", status_col=None, out=sys.stdout) -> bool:
    text, _ = load(path)
    h = sha(text)
    if path.suffix.lower() == ".csv":
        fields, rows, status = csv_rows(text, text_col, status_col)
        changed = False
        for row in rows:
            if not skipped_row(row, status):
                fixed = fix_text(row[text_col] or "", rules)
                changed, row[text_col] = changed or fixed != (row[text_col] or ""), fixed
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\r\n" if "\r\n" in text else "\n")
        w.writeheader()
        w.writerows(rows)
        new = buf.getvalue() if changed else text
        if changed:
            same_cells(text, new, fields, text_col, path)
    else:
        if is_published(text):
            print(f"{shown(str(path))}: published, never rewritten", file=out)
            return False
        new = fix_text(text, rules)
    if new == text:
        print(f"{shown(str(path))}: nothing to fix automatically", file=out)
        return False
    diff = difflib.unified_diff(text.splitlines(), new.splitlines(), str(path), str(path) + " (fixed)", lineterm="", n=0)
    for row in diff:
        print(shown(row), file=out)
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
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b"
# Numerals that stay: the number of a list item, a day of a month and a number with a unit (references/style-sheet.md).
NUMERAL_STAYS = re.compile(rf"^[\s>#*+-]*\d[.)]\s|\b{MONTH}\.? \d\b|\b\d {MONTH}"
                           r"|\b\d (?:[kKMGTP]i?B|ms|ns|s|sec|min|h|hrs?|mm|cm|m|km|mg|g|kg|ml|l|px|pt|rem|em|k?W|[kMG]?Hz|\u00b0[CF])\b")
# For sentence length: front matter and code are left out, a heading, a list item and a table row each stand alone.
NOT_PROSE = re.compile(r"\A\ufeff?---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)|^[ \t>]*(`{3,}|~{3,}).*?(?:^[ \t>]*\1[^\n]*$|\Z)", re.S | re.M)
BLOCK = re.compile(r"\n(?=[ \t]*\n|[ \t>]*(?:[-*+\u2022]|\d+[.)])[ \t]|[ \t]*\||#{1,6}[ \t])")


def style_texts(paths, text_col="text", status_col=None, tally=None):
    """Yield (label, text) for every unpublished file or CSV row."""
    tally = tally or Tally()
    for path in expand(paths, tally.other, tally.links):
        raw = tally.read(path)
        if raw is None:
            continue
        if path.suffix.lower() == ".csv":
            try:
                _, rows, status = csv_rows(raw, text_col, status_col)
            except ValueError as exc:
                raise ValueError(f"{path}: {exc}")
            for i, row in enumerate(rows, 2):
                if skipped_row(row, status):
                    tally.published += 1
                    continue
                tally.checked += 1
                yield f"{path}:row{i}", row.get(text_col) or ""
        elif is_published(raw):
            tally.published += 1
        else:
            tally.checked += 1
            yield str(path), raw


SERIAL_COMMA = re.compile(r"\b[\w'-]{1,60}(?: [\w'-]{1,60}){0,3}, [\w'-]{1,60}(?: [\w'-]{1,60}){0,3}, (?:and|or) \w+", re.I)
DOUBLED = re.compile(r"\b(\w+)[^\S\n]+\1\b", re.I)
HEADING = re.compile(r"^#{1,6}\s+(\S.*)$")
MINOR_WORDS = set("a an and as at but by for from in into nor of on or per the to vs via with".split())


def title_case(heading: str) -> bool:
    """True when every word after the first starts with a capital, ignoring short joining words."""
    words = [w for w in re.findall(r"[A-Za-z][\w'-]*", heading)]
    rest = [w for w in words[1:] if w.lower() not in MINOR_WORDS]
    return len(rest) >= 2 and all(w[0].isupper() and not w.isupper() for w in rest)


def style_check(items, max_words=30, numbers="words-under-10", serial_comma="flag", headings="sentence"):
    """Return flag-only findings as (label, kind, detail). Nothing is ever rewritten by this check."""
    found, spellings, dates, plain = [], {}, {}, set()
    for label, text in items:
        text = text.replace("\r\n", "\n")
        lines = text.split("\n")
        # A list or a doubled word may wrap over a line. The line end becomes a space, a heading stays on its own.
        folded = re.sub(r"(?m)^(?!#)(.*\S)\n(?=[^\W\d_])", r"\1 ", text)
        folded = folded if len(folded) == len(text) else text
        starts = [0] + [m.end() for m in re.finditer("\n", text)]

        def at(rx):
            by_line = {}
            for m in rx.finditer(folded):
                by_line.setdefault(bisect.bisect_right(starts, m.start()), []).append(m)
            return by_line

        commas, doubles = at(SERIAL_COMMA), at(DOUBLED)
        for n, line in enumerate(lines, 1):
            if serial_comma == "flag":
                for m in commas.get(n, ()):
                    found.append((f"{label}:{n}", "comma before final and/or", m.group(0)))
            h = HEADING.match(line)
            title = h.group(1).rstrip().rstrip("#").rstrip() if h else ""
            if headings == "sentence" and title_case(title):
                found.append((f"{label}:{n}", "title case heading", f"{title} (style sheet: sentence case)"))
            for m in doubles.get(n, ()):
                if not m.group(1).isdigit():
                    found.append((f"{label}:{n}", "doubled word", m.group(0)))
            if numbers == "words-under-10":
                for m in re.finditer(r"(?<![\w.,/:$€£₹-])([1-9])(?![\w/:%-]|[.,]\d)", NUMERAL_STAYS.sub(lambda m: "x" * len(m.group(0)), line)):
                    found.append((f"{label}:{n}", "numeral under 10", f"{m.group(1)} (style sheet: write '{NUMBER_WORDS[int(m.group(1)) - 1]}')"))
        prose = re.sub(r"(?m)^(#{1,6}[ \t].*)$", r"\1\n", NOT_PROSE.sub("\n\n", text))
        for sent in (s for block in BLOCK.split(prose) for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", block).strip())):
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
        plain.update(re.findall(r"\b[a-z]{4,}\b", low))
        for form, rx in DATE_FORMS.items():
            if rx.search(text):
                dates.setdefault(form, []).append(label)
    for pair, seen in spellings.items():
        if "-" in pair[0] and pair[1] in plain:
            seen.add(pair[1])
        if len(seen) > 1:
            found.append(("file set", "inconsistent spelling", " vs ".join(sorted(seen))))
    if len(dates) > 1:
        found.append(("file set", "mixed date formats", "; ".join(f"{k} in {len(v)} file(s)" for k, v in dates.items())))
    return found


def style(paths, text_col="text", status_col=None, max_words=30, numbers="words-under-10", out=sys.stdout,
          serial_comma="flag", headings="sentence", tally=None) -> int:
    tally = tally or Tally()
    found = style_check(style_texts(paths, text_col, status_col, tally), max_words, numbers, serial_comma, headings)
    for where, kind, detail in found:
        print(shown(f"{where}: {kind}: {detail}"), file=out)
    if tally.checked:
        print(f"{len(found)} style flag(s). Flag only: fix by hand against the style sheet.", file=out)
    tally.close(out)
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
    try:
        return run(argv)
    except (OSError, ValueError, RuntimeError, csv.Error, re.error) as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 2


def run(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("scan", "apply", "style"))
    p.add_argument("paths", nargs="+")
    p.add_argument("--rules", help="extra rules file, added to the defaults")
    p.add_argument("--only-rules", action="store_true", help="use only --rules, not the defaults")
    p.add_argument("--no-tells", action="store_true", help="scan: only the word list, not the patterns")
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
        print(f"rules from {shown(a.rules)}, named in the profile {shown(a.profile)}", file=sys.stderr, flush=True)
        if a.cmd == "apply" and a.write:
            raise ValueError(f"these rules were not chosen by you, so nothing is written. Read the file, then add --rules {shown(a.rules)}")
    elif not a.rules and facts.get("rules_file"):
        print(f"note: the rules file of the profile was not found and not used: {facts['rules_file']}", file=sys.stderr)
    if a.only_rules and not a.rules:
        raise ValueError("--only-rules needs --rules")
    absent = [x for x in a.paths if not pathlib.Path(x).exists()]
    if absent:
        raise ValueError("no such file or folder: " + ", ".join(absent))
    text = "" if a.only_rules else DEFAULT_RULES
    if a.rules:
        own = load(a.rules)[0]
        if not parse_rules(own):
            raise ValueError(f"the rules file {a.rules} holds no rule")
        text += "\n" + own
    rules = parse_rules(text) + ([] if a.no_tells or a.only_rules else tell_rules())
    if _pick(None, facts, "long_dash", _choice("flag", "allow"), "flag") == "allow":
        rules = [r for r in rules if not r[2].startswith("re:" + DASH)]
    tally = Tally()
    if a.cmd == "apply":
        files = list(expand(a.paths, tally.other, tally.links))
        for path in files:
            apply(path, rules, a.write, a.text_col, a.status_col)
        tally.say_links()
        if not files:
            print("nothing was checked: no text file found")
        return 0 if files else 2
    if a.cmd == "style":
        n = style(a.paths, a.text_col, a.status_col, a.max_words, a.numbers, serial_comma=a.serial_comma,
                  headings=a.headings, tally=tally)
    else:
        n = scan(a.paths, rules, a.text_col, a.status_col, tally=tally)
    if tally.empty():
        return 2
    if a.fail and n:
        return 1
    return 2 if a.fail and tally.unread else 0


if __name__ == "__main__":
    sys.exit(main())
