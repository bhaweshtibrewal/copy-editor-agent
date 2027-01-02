#!/usr/bin/env python3
"""Measure how an author writes and show where a draft leaves that voice. Standard library only, no network, any language that
puts spaces between words.

  python3 voice_card.py own/ --out voice-card.md            measure your own pieces, write the card (never over a file)
  python3 voice_card.py own/ --draft draft.md               compare a draft with them
  python3 voice_card.py posts.csv --text-col text --draft draft.md      each row of an export is one piece

The limits are not ours. For each habit the script takes the lowest and the highest value among your own pieces. A draft outside that
range is flagged. Give it 5 to 10 pieces you wrote yourself, before you used a writing tool. Fewer than 3 pieces or 400
words stop the run (our rule of thumb): the range would mean nothing.

What it does not see: whether the draft is good or true, humour, rhythm inside a sentence and irony. A new subject brings new words, so
the word list is for reading, not a fault. A draft under 80 words is too short for the ranges. Text without spaces between
words (Chinese, Japanese, Thai) stops the run. It is no
author detector: two people can share all ranges. Exit codes: 0 up to two places outside your range, 1 more, 2 nothing measured.
"""
import argparse
import collections
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slop_sweep as ss  # noqa: E402

WORD = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*")
NO_SPACES = re.compile(r"[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u9fff]")
ENDS = re.compile(r"(?<=[.!?\u2026])[\"'\u201d\u2019)]*\s+")
SHORT, LONG = 6, 25
NORMAL = 2  # measured on four old authors, see references/voice-card.md
HABITS = [  # key, how it reads, decimals, smallest gap that counts
    ("middle", "words in a typical sentence", 0, 2),
    ("spread", "difference between a short and a long sentence", 0, 2),
    ("short", f"sentences of {SHORT} words or fewer, in 100", 0, 5),
    ("long", f"sentences over {LONG} words, in 100", 0, 5),
    ("paragraph", "sentences in a typical paragraph", 1, 1),
    ("question", "questions in 100 sentences", 0, 4),
    ("shout", "exclamation marks in 100 sentences", 0, 4),
    ("comma", "commas in 100 words", 1, 1.5),
    ("colon", "colons and semicolons in 1,000 words", 0, 5),
    ("dash", "dashes between words in 1,000 words", 0, 3),
    ("bracket", "brackets in 1,000 words", 0, 4),
    ("apostrophe", "words with an apostrophe (don't, it's) in 1,000 words", 0, 8),
    ("bullet", "bullet lines in 1,000 words", 0, 8),
]


def paragraphs(text):
    """[(line number, text)] of running text and the number of bullet lines. Front matter, code, headings and tables are left out."""
    text = text.replace("\r\n", "\n")
    text = re.sub(r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    text = re.sub(r"^(`{3,}|~{3,}).*?(?:^\1[^\n]*|\Z)", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S | re.M)
    out, now, start, bullets = [], [], 0, 0
    for n, line in enumerate(text.split("\n") + [""], 1):
        star = re.match(r"[ \t>]*\*[ \t]+(?=\S)", line)
        if re.fullmatch(r"[ \t>]*([-*_=])(?:[ \t]*\1){2,}[ \t]*", line):
            line, star = "", None  # a ruled line
        line = re.sub(r"\]\([^)]*\)|https?://\S+|[*_`>]", " ", line).strip()
        bullet = re.match(r"(?:[-+\u2022]|\d+[.)])\s+(.*)", line) or star
        if bullet:
            bullets += 1
        if not line or bullet or line.startswith(("#", "|")):
            if now:
                out.append((start, " ".join(now)))
            now = []
            continue
        start = start if now else n
        now.append(line)
    return out, bullets


def sentences(text):
    return [s.strip() for s in ENDS.split(text) if WORD.search(s)]


def measure(text):
    """The habits of one piece, or None when it holds no running text."""
    paras, bullets = paragraphs(text)
    sents = [s for _, p in paras for s in sentences(p)]
    body = " ".join(p for _, p in paras)
    words = len(WORD.findall(body))
    if not sents:
        return None
    lens = sorted(len(WORD.findall(s)) for s in sents)
    cut = lambda q: lens[min(len(lens) - 1, int(q * len(lens)))]  # noqa: E731
    share = lambda n, base, per: per * n / base  # noqa: E731
    return dict(words=words, sents=sents, paras=paras, middle=statistics.median(lens), spread=cut(0.9) - cut(0.1),
                short=share(sum(x <= SHORT for x in lens), len(lens), 100), long=share(sum(x > LONG for x in lens), len(lens), 100),
                paragraph=statistics.median(len(sentences(p)) for _, p in paras),
                question=share(sum("?" in s[-3:] for s in sents), len(sents), 100), shout=share(body.count("!"), len(sents), 100),
                comma=share(body.count(","), words, 100), colon=share(len(re.findall(r"[:;](?=\s|$)", body)), words, 1000),
                dash=share(len(re.findall(r"[\u2013\u2014]|\s-\s", body)), words, 1000), bracket=share(body.count("("), words, 1000),
                apostrophe=share(len(re.findall(r"[^\W\d_]['\u2019][^\W\d_]", body)), words, 1000), bullet=share(bullets, words, 1000))


def load(paths, col):
    """([(name, text)], files that could not be read)."""
    out, bad, other, links = [], [], [], []
    for path in ss.expand(paths, other, links):
        try:
            text = ss.load(path)[0]
        except (OSError, ValueError) as exc:
            bad.append(f"{path} ({getattr(exc, 'strerror', None) or 'not UTF-8 text'})")
            continue
        if path.suffix.lower() == ".csv":
            out += [(f"{path.name} row {i}", r[col] or "") for i, r in enumerate(ss.csv_rows(text, col, None)[1], 2)]
        else:
            out.append((path.name, text))
    other = [p for p in other if not os.path.basename(p).startswith(".")]
    bad += [f"{len(x)} {what}" for x, what in ((other, "file(s) with other endings"), (links, "link(s) to other files")) if x]
    return out, bad


def openers(piece):
    return [WORD.search(s).group(0).lower() for s in piece["sents"]]


def runs(piece, n=3):
    """Every run of n words inside one sentence, once per piece."""
    out = set()
    for s in piece["sents"]:
        w = [x.lower() for x in WORD.findall(s)]
        out |= {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
    return out


def bounds(pieces, key):
    values = [p[key] for p in pieces]
    return min(values), max(values)


def fmt(v, places):
    return f"{v:.{places}f}"


def card(pieces, names):
    words = sum(p["words"] for p in pieces)
    first = collections.Counter(o for p in pieces for o in openers(p)).most_common(8)
    own = collections.Counter(r for p in pieces for r in runs(p))
    phrases = [r for r, n in own.most_common(200) if n >= max(3, len(pieces) // 3)][:10]
    lines = ["# Voice card", "", f"Measured from {len(pieces)} pieces, {words:,} words. Lowest and highest are your own.", "",
             "| Habit | Lowest | Typical | Highest |", "|---|---|---|---|"]
    for key, label, places, _ in HABITS:
        lo, hi = bounds(pieces, key)
        lines.append(f"| {label} | {fmt(lo, places)} | {fmt(statistics.median(p[key] for p in pieces), places)} | {fmt(hi, places)} |")
    lines += ["", "**First words of your sentences:** " + ", ".join(f"{w} ({n})" for w, n in first), "",
              "**Phrases you come back to:** " + ("; ".join(phrases) if phrases else "none in three or more pieces"), "", "**How you begin and end**", ""]
    for name, p in list(zip(names, pieces))[:8]:
        lines.append(f"- {name}: \"{p['sents'][0][:110]}\" ... \"{p['sents'][-1][:110]}\"")
    return "\n".join(lines) + "\n"


def compare(pieces, draft):
    """[lines] of what leaves the author's range, then the paragraphs and the new words. The first item is the number of flags."""
    flags, notes = [], []
    for key, label, places, gap in HABITS:
        lo, hi = bounds(pieces, key)
        v = draft[key]
        if v > hi + gap or v < lo - gap:
            flags.append(f"{label}: {fmt(v, places)}. Yours: {fmt(lo, places)} to {fmt(hi, places)}")
    lengths = lambda text: [len(WORD.findall(s)) for s in sentences(text)]  # noqa: E731
    top = max(statistics.mean(lengths(t)) for p in pieces for _, t in p["paras"] if sentences(t))
    for line, text in draft["paras"]:
        mean = statistics.mean(lengths(text)) if sentences(text) else 0
        if mean > top + 2:
            flags.append(f"line {line}: {mean:.0f} words per sentence. Your heaviest paragraph has {top:.0f}: \"{text[:60]}...\"")
    first = openers(draft)
    for i in range(len(first) - 2):
        same = first[i] == first[i + 1] == first[i + 2]
        if same and (i == 0 or first[i - 1] != first[i]) and not any(o[j] == o[j + 1] == o[j + 2] for o in map(openers, pieces) for j in range(len(o) - 2)):
            flags.append(f"three sentences in a row begin with \"{first[i]}\". You never do that")
    known = {w.lower() for p in pieces for s in p["sents"] for w in WORD.findall(s)}
    fresh = collections.Counter(w.lower() for s in draft["sents"] for w in WORD.findall(s) if len(w) > 5 and w.lower() not in known)
    if fresh:
        notes.append("long words you never used in these pieces: " + ", ".join(w for w, _ in fresh.most_common(15)))
    return flags, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("own", nargs="+", help="files, folders or a .csv with pieces you wrote yourself")
    ap.add_argument("--draft", help="the text to compare")
    ap.add_argument("--out", help="write the card to this new file")
    ap.add_argument("--text-col", default="text", help="the column of a .csv that holds the text")
    a = ap.parse_args(argv)
    bad = []
    try:
        absent = [p for p in a.own + ([a.draft] if a.draft else []) if not os.path.exists(p)]
        if absent:
            raise ValueError("no such file or folder: " + ", ".join(absent))
        if a.out and os.path.exists(a.out):
            raise ValueError(f"{a.out} exists already: nothing written")
        texts, bad = load(a.own, a.text_col)
        if a.draft:
            same = os.path.realpath(a.draft)
            if any(os.path.realpath(p) == same for p in ss.expand(a.own)):
                raise ValueError("the draft is one of your own pieces: move it out of that folder")
        draft = ss.load(a.draft)[0] if a.draft else ""
        everything = "".join(t for _, t in texts) + draft
        if len(NO_SPACES.findall(everything)) > 0.1 * max(1, len(everything)):
            raise ValueError("this language puts no spaces between words: it cannot be measured here")
        both = [(n, m) for n, m in ((n, measure(t)) for n, t in texts) if m]
        names, pieces = [n for n, _ in both], [m for _, m in both]
        words = sum(p["words"] for p in pieces)
        if len(pieces) < 3 or words < 400:
            raise ValueError(f"{len(pieces)} piece(s) with {words} words: give at least 3 pieces and 400 words you wrote yourself")
        new = measure(draft) if a.draft else None
        if a.draft and not new:
            raise ValueError(f"the draft {a.draft} holds no running text")
        if a.out:
            with open(a.out, "w", encoding="utf-8") as fh:
                fh.write(card(pieces, names))
    except (OSError, ValueError, ss.csv.Error) as exc:
        print(f"nothing was measured: {exc}", file=sys.stderr)
        for b in bad:
            print(f"not read: {b}", file=sys.stderr)
        return 2
    print(f"measured {len(pieces)} of your pieces, {words:,} words" + (f"; {len(texts) - len(pieces)} held no running text" if len(texts) > len(pieces) else ""))
    for b in bad:
        print(f"not read: {b}")
    if a.out:
        print(f"card written: {a.out}")
    elif not a.draft:
        print(card(pieces, names))
    if not a.draft:
        return 0
    if new["words"] < 80:
        print(f"the draft has {new['words']} words: too short for the ranges, read the result as a hint")
    flags, notes = compare(pieces, new)
    for f in flags:
        print(f"OUTSIDE  {f}")
    for n in notes:
        print(f"look at  {n}")
    if not flags:
        print("inside your own range. That says nothing about whether the draft is good or true")
    elif len(flags) <= NORMAL:
        print(f"{len(flags)} place(s) outside your own range: one or two are normal, even for your own next piece")
    else:
        print(f"{len(flags)} places outside your own range: this does not read like you")
    return 1 if len(flags) > NORMAL else 0


if __name__ == "__main__":
    sys.exit(main())
