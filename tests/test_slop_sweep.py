import io
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills/copy-editor-agent/scripts"))
import slop_sweep as ss

RULES = ss.parse_rules(ss.DEFAULT_RULES)


def test_finds_flag_and_fix_rules():
    hits = ss.find("We utilize a seamless flow.\nLet's dive in now.", RULES)
    found = {h["match"].lower(): h["fix"] for h in hits}
    assert found["utilize"] == "use" and found["seamless"] is None and "let's dive in" in found


def test_regex_rule_and_dash():
    hits = ss.find("It is not just a tool, it's a mindset." + chr(0x2014) + " really", RULES)
    labels = [h["rule"] for h in hits]
    assert any(l.startswith("re:\\bnot") for l in labels) and "re:" + chr(0x2014) in labels


def test_word_boundaries():
    assert not ss.find("The delver said hello.", RULES)


def test_fix_keeps_case_and_removes_filler():
    out = ss.fix_text("Utilize the map. It is important to note that the bridge is shut.", RULES)
    assert out == "Use the map. The bridge is shut.", out


def test_published_front_matter_is_skipped():
    text = "---\nstatus: Published\n---\nWe utilize it."
    assert ss.is_published(text)
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "a.md"
        p.write_text(text)
        assert ss.apply(p, RULES, write=True, out=io.StringIO()) is False
        assert p.read_text() == text


def test_dry_run_writes_nothing_and_write_keeps_backup():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "draft.md"
        p.write_text("We utilize ropes.\n")
        ss.apply(p, RULES, write=False, out=io.StringIO())
        assert p.read_text() == "We utilize ropes.\n"
        assert ss.apply(p, RULES, write=True, out=io.StringIO())
        assert p.read_text() == "We use ropes.\n"
        assert (pathlib.Path(d) / "draft.md.bak").read_text() == "We utilize ropes.\n"


def test_compare_and_set_refuses_changed_file():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "x.md"
        p.write_text("one")
        stale = ss.sha("one")
        p.write_text("edited by someone else")
        try:
            ss.write_checked(p, stale, "new")
            raise AssertionError("should refuse")
        except RuntimeError as e:
            assert "changed since" in str(e)
        assert p.read_text() == "edited by someone else"


def test_csv_skips_posted_rows():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "posts.csv"
        p.write_text("id,status,body\n1,draft,We utilize kites.\n2,Posted,We utilize boats.\n")
        out = io.StringIO()
        assert ss.scan([str(p)], RULES, "body", "status", out=out) == 1
        ss.apply(p, RULES, write=True, text_col="body", status_col="status", out=io.StringIO())
        body = p.read_text()
        assert "We use kites." in body and "We utilize boats." in body


def test_clean_file_is_left_byte_for_byte():
    text = "---\ntitle: notes\nstatus: draft\n---\nA long line that wraps\nonto a lowercase line.\n\n```\nname    size\na       1\n```\n"
    assert ss.fix_text(text, RULES) == text
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "clean.md"
        p.write_text(text)
        out = io.StringIO()
        assert ss.apply(p, RULES, write=True, out=out) is False
        assert "nothing to fix" in out.getvalue() and p.read_text() == text


def test_lowercase_filler_mid_sentence():
    assert ss.fix_text("The pump, needless to say, is loud.", RULES) == "The pump, is loud."


def test_style_flags_each_kind_and_writes_nothing():
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    a = d / "a.md"
    b = d / "b.md"
    a.write_text("We shipped the the export on 2026-01-31. The e-mail went to 3 teams.\n", encoding="utf-8")
    b.write_text("Our email colour test ran on 31 January 2026 and the color stayed.\n", encoding="utf-8")
    before = (a.read_bytes(), b.read_bytes())
    found = ss.style_check(ss.style_texts([str(d)]))
    kinds = {k for _, k, _ in found}
    assert {"doubled word", "numeral under 10", "inconsistent spelling", "mixed date formats"} <= kinds, found
    details = " ".join(x for _, k, x in found if k == "inconsistent spelling")
    assert "e-mail vs email" in details and "color vs colour" in details, details
    assert (a.read_bytes(), b.read_bytes()) == before


def test_style_long_sentence_and_clean_text():
    long = " ".join(["word"] * 35) + "."
    found = ss.style_check([("x.md", long)], max_words=30)
    assert any(k == "long sentence" for _, k, _ in found)
    assert ss.style_check([("y.md", "Short and clean. Ten teams agreed.")]) == []


def test_style_serial_comma_and_title_case_headings():
    text = "# Getting Started With Billing Exports\n\nWe ship apples, pears" + chr(44) + " and plums.\n\n## How to pay\n"
    kinds = [k for _, k, _ in ss.style_check([("d.md", text)], numbers="off")]
    assert kinds.count("comma before final and/or") == 1 and kinds.count("title case heading") == 1


def test_style_house_options_turn_rules_off():
    text = "# Getting Started With Billing Exports\n\nWe ship apples, pears" + chr(44) + " and plums.\n"
    found = ss.style_check([("d.md", text)], numbers="off", serial_comma="off", headings="off")
    assert not found


def test_style_no_false_hit_on_two_items_or_sentence_case():
    text = "# How we bill teams\n\nWe ship apples and pears, then plums.\n"
    assert not ss.style_check([("d.md", text)], numbers="off")


def test_new_stock_phrases_flagged():
    hits = ss.find("This underscores our world-class approach.", RULES)
    assert {h["match"].lower() for h in hits} >= {"this underscores", "world-class"}


def _in_empty_dir(body):
    import os
    import tempfile
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            assert not os.path.exists(".crew")
            body(tmp)
        finally:
            os.chdir(old)


def test_scripts_run_with_no_crew_folder():
    import os
    import subprocess
    import sys as _sys
    scripts = sorted((pathlib.Path(__file__).resolve().parents[1] / "skills").glob("*/scripts/*.py"))
    assert scripts
    def body(tmp):
        for s in scripts:
            r = subprocess.run([_sys.executable, "-I", str(s), "--help"], capture_output=True, text=True, cwd=tmp,
                               timeout=60)
            assert r.returncode == 0, (s.name, r.stderr)
        assert not os.path.exists(".crew")
    _in_empty_dir(body)


def test_profile_switches_punctuation():
    import contextlib, os
    def body(tmp):
        pathlib.Path("d.md").write_text("We shipped apples, pears" + chr(44) + " and plums.\n", encoding="utf-8")
        pathlib.Path("e.md").write_text("It works " + ss.DASH + " mostly.\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            assert ss.main(["style", "d.md", "--fail"]) == 1
            assert ss.main(["scan", "e.md", "--fail"]) == 1
        os.makedirs(".crew")
        pathlib.Path(".crew/profile.md").write_text("serial_comma: off\nlong_dash: allow\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            assert ss.main(["style", "d.md", "--fail"]) == 0
            assert ss.main(["scan", "e.md", "--fail"]) == 0
            assert ss.main(["style", "d.md", "--fail", "--serial-comma", "flag"]) == 1, "the flag wins"
    _in_empty_dir(body)
