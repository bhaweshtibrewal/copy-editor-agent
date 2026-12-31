"""Tests for voice_card.py. The author and every text are invented."""
import contextlib
import io
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "copy-editor-agent"
sys.path.insert(0, str(SKILL / "scripts"))
import slop_sweep as ss  # noqa: E402
import voice_card as V  # noqa: E402

OWN = ROOT / "examples" / "own"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = V.main([str(a) for a in args])
    return code, out.getvalue()


def folder(**files):
    d = pathlib.Path(tempfile.mkdtemp())
    for name, body in files.items():
        (d / f"{name}.md").write_bytes(body if isinstance(body, bytes) else body.encode())
    return d


def test_nothing_or_too_little_is_exit_2():
    d = folder(a="")
    assert run(d)[0] == 2 and run(d / "none")[0] == 2
    assert run(folder(a="One line only."))[0] == 2
    code, said = run(folder(a="Short text. " * 300))
    assert code == 2 and "1 piece(s)" in said
    code, said = run(OWN, "--draft", d / "a.md")
    assert code == 2 and "no running text" in said
    assert run(OWN, "--draft", OWN / "01-invoices.md")[0] == 2, "a draft must not be compared with itself"


def test_a_file_that_is_no_text_is_named():
    d = folder(z=b"\xff\xfe\x00bad\xff")
    for f in OWN.iterdir():
        (d / f.name).write_text(f.read_text())
    (d / "y.txt").write_bytes(b"caf\xe9 bad")
    assert "not read" in run(d)[1]


def test_a_language_without_spaces_stops():
    body = "これは文章です。" * 60
    code, said = run(folder(a=body, b=body, c=body))
    assert code == 2 and "no spaces between words" in said


def test_csv_quotes_a_comma_and_a_missing_column():
    d = pathlib.Path(tempfile.mkdtemp())
    text = 'I said ""no"", and he left. It took 1,234.50 euros and all of 2026-12-31. Why? I know why. ' * 12
    (d / "p.csv").write_text("id,text\n" + "".join(f'{i},"{text}"\n' for i in range(3)))
    code, said = run(d / "p.csv")
    assert code == 0 and "3 pieces" in said, said
    code, said = run(d / "p.csv", "--text-col", "body")
    assert code == 2 and "not found" in said


def test_code_headings_links_and_front_matter_do_not_count():
    a = V.measure("---\ntitle: x y z\n---\n# A Long Heading Here\n\n```\ncode code code. code\n```\n\nSee [the page](https://a.b/c-d) now. Fine.\n")
    assert a["words"] == 5 and len(a["sents"]) == 2, a
    assert V.measure("- one thing\n- two things\n\nText here.\n")["bullet"] > 0


def test_the_line_number_is_the_one_in_the_file():
    long = "word " * 60 + "end."
    d = folder(d=f"---\nstatus: draft\n---\n\nShort one. Why not?\n\n{long}\n")
    assert "line 7: 61 words per sentence" in run(OWN, "--draft", d / "d.md")[1]


def test_another_alphabet_is_measured():
    a = V.measure("Я написал письмо. Почему?")
    assert a["words"] == 4 and a["question"] == 50


def test_the_card_is_never_written_over():
    f = pathlib.Path(tempfile.mkdtemp(), "card.md")
    assert run(OWN, "--out", f)[0] == 0 and "Lowest" in f.read_text()
    f.write_text("mine")
    assert run(OWN, "--out", f)[0] == 2 and f.read_text() == "mine"


def test_the_worked_example_is_what_the_scripts_print():
    text = (SKILL / "references" / "worked-example.md").read_text()
    for name, want in (("own-draft.md", 1), ("own-after.md", 0)):
        code, said = run(OWN, "--draft", ROOT / "examples" / name)
        assert code == want and said.strip() in text, said
        assert (ROOT / "examples" / name).read_text().strip() in text
    out = io.StringIO()
    ss.scan([ROOT / "examples" / "own-draft.md"], ss.parse_rules(ss.DEFAULT_RULES) + ss.tell_rules(), out=out)
    assert out.getvalue().replace(str(ROOT / "examples") + "/", "").strip() in text
