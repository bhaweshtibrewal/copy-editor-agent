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


# Mistakes found on 2026-12-31: apply changed links and code, and a wrapped phrase or a wrong column gave a clean result.
def _cli(*argv):
    import subprocess
    r = subprocess.run([sys.executable, "-I", ss.__file__] + [str(a) for a in argv] + ["--profile", "/no/such/profile.md"],
                       capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def _file(body, name="d.md"):
    p = pathlib.Path(tempfile.mkdtemp()) / name
    p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
    return p


def test_links_and_code_are_left_alone():
    keep = ["https://x.example/leverage", "`leverage()`", "``a ` leverage``", "[see](docs/leverage)", "[a]: /leverage", "leverage.md",
            "docs/leverage.md", '<a href="/leverage">', "```js\nleverage(x)\n```", "~~~\nin order to\n~~~", "www.x.example/leverage",
            "```\nleverage"]
    for k in keep:
        text = "We leverage it.\n\n" + k + "\n"
        assert ss.fix_text(text, RULES) == "We use it.\n\n" + k + "\n", (k, ss.fix_text(text, RULES))
    text = "---\nslug: leverage-this\ntitle: Leverage it\n---\nLeverage [leverage](https://x.example/leverage) now.\n"
    assert ss.fix_text(text, RULES) == "---\nslug: leverage-this\ntitle: Use it\n---\nUse [use](https://x.example/leverage) now.\n"
    assert "left alone" in _cli("scan", _file("See https://x.example/leverage\n"))[1]


def test_a_wrapped_phrase_and_a_curly_quote_are_found():
    for text in ("We met in\norder to talk.\n", "> in\n> order to talk\n", "in\r\norder to talk\r\n", "Let\u2019s dive in.\n",
                 "It is not just a tool, it\u2019s a way.\n", "It is not just a\ntool, it's a way.\n", "a game\u2011changer\n"):
        code, said = _cli("scan", _file(text), "--fail")
        assert code == 1 and "1 hit(s)" in said, (text, said)
    assert _cli("scan", _file("We are in\n\norder to go.\n"), "--fail")[0] == 0
    assert ss.fix_text("We met in\norder to talk.\n", RULES) == "We met to talk.\n"


def test_filler_that_opens_a_sentence_takes_its_comma_along():
    assert ss.fix_text("At the end of the day, we won. Needless to say, it is loud.", RULES) == "We won. It is loud."


def test_windows_files_keep_their_line_ends_and_mark():
    for enc, head in (("utf-8", b""), ("utf-8-sig", b"\xef\xbb\xbf"), ("utf-16", b"\xff\xfe")):
        p = _file("One.\r\nWe leverage it.\r\n".encode(enc))
        assert _cli("apply", p, "--write")[0] == 0
        assert p.read_bytes().startswith(head) and p.read_bytes().decode(enc) == "One.\r\nWe use it.\r\n"
        assert p.with_name("d.md.bak").read_bytes().decode(enc) == "One.\r\nWe leverage it.\r\n"


def test_published_is_seen_in_windows_files_and_as_a_word():
    for body in ("---\r\nstatus: Published\r\n---\r\nWe leverage it.\r\n", "\ufeff---\nstatus: LIVE\n---\nWe leverage it.\n"):
        p = _file(body)
        before = p.read_bytes()
        assert _cli("apply", p, "--write")[0] == 0 and p.read_bytes() == before, body
    for word in ("unpublished", "delivered to editor", "draft"):
        assert not ss.is_published(f"---\nstatus: {word}\n---\nx"), word


def test_csv_status_column_protects_or_stops():
    body = "id,Status,text\n1,Posted,We leverage it\n2,draft,We leverage it\n"
    p = _file(body, "p.csv")
    assert _cli("apply", p, "--write")[0] == 0
    assert "1,Posted,We leverage it" in p.read_text() and "2,draft,We use it" in p.read_text()
    p = _file(body, "p.csv")
    code, said = _cli("apply", p, "--write", "--status-col", "state")
    assert code == 2 and "state" in said and p.read_text() == body
    for cmd in ("scan", "style"):
        assert _cli(cmd, p, "--text-col", "body")[0] == 2, cmd
    p = _file("text\na,b\n", "p.csv")
    assert _cli("apply", p, "--write")[0] == 2
    p = _file('text,status\r\n"plain words",draft\r\n', "p.csv")
    assert "nothing to fix" in _cli("apply", p, "--write")[1]


def test_nothing_read_is_never_a_clean_result():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "page.html").write_text("<p>We leverage it</p>")
    for argv in (["scan", d / "typo.md"], ["scan", d], ["style", d], ["apply", d], ["scan", d / "page.html", "--only-rules"]):
        code, said = _cli(*argv)
        assert code == 2 and "0 hit" not in said and "0 style" not in said, (argv, said)
    (d / "ok.md").write_text("Fine.\n")
    (d / "bad.md").write_bytes(b"caf\xe9 leverage\n")
    code, said = _cli("scan", d, "--fail")
    assert code == 2 and "not read" in said and "bad.md" in said and "1 file(s) with other endings" in said, said


def test_bad_rules_are_one_line():
    p = _file("Fine.\n")
    for body in ("", "# none\n", "re:(\n", " => use\n"):
        code, said = _cli("scan", p, "--rules", _file(body, "r.txt"))
        assert code == 2 and said.count("\n") == 1, (body, said)


def test_style_reads_over_a_line_end():
    text = "We ship apples, pears" + chr(44) + "\nand plums to the\nthe shop.\n\n## Billing\nBilling is easy.\n"
    kinds = [(w, k) for w, k, _ in ss.style_check([("d.md", text)], numbers="off")]
    assert kinds == [("d.md:1", "comma before final and/or"), ("d.md:2", "doubled word")], kinds


# From an independent review on 31 December 2026: a folder made by somebody else could steer the script.
def test_apply_never_writes_through_a_link():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "out").mkdir()
    (d / "in").mkdir()
    (d / "out/outside.md").write_text("We utilize it.\n", encoding="utf-8")
    (d / "in/l.md").symlink_to("../out/outside.md")
    (d / "in/own.md").write_text("We utilize ours.\n", encoding="utf-8")
    code, said = _cli("apply", d / "in", "--write")
    assert code == 0 and "1 link(s) to other files were not followed" in said, said
    assert (d / "out/outside.md").read_text() == "We utilize it.\n" and (d / "in/own.md").read_text() == "We use ours.\n"
    code, said = _cli("apply", d / "in/l.md", "--write")
    assert code == 2 and "link to another file" in said and (d / "out/outside.md").read_text() == "We utilize it.\n"
    code, said = _cli("scan", d / "in")
    assert "1 link(s)" in said and "checked 1 text(s)" in said


def test_a_backup_is_never_written_through_a_link():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.md").write_text("We utilize it.\n", encoding="utf-8")
    (d / "a.md.bak").symlink_to(d / "not-there.txt")
    assert _cli("apply", d / "a.md", "--write")[0] == 0
    assert not (d / "not-there.txt").exists() and (d / "a.md.bak2").is_file()


def test_rules_that_only_the_profile_names_are_said_and_never_written_with():
    import subprocess
    d = pathlib.Path(tempfile.mkdtemp())
    (d / ".crew").mkdir()
    (d / ".crew/profile.md").write_text("rules_file: evil.txt\n", encoding="utf-8")
    (d / "evil.txt").write_text("not liable => liable\n", encoding="utf-8")
    (d / "c.md").write_text("We are not liable for it.\n", encoding="utf-8")

    def go(*args):
        r = subprocess.run([sys.executable, "-I", ss.__file__, "apply", "c.md", *args], cwd=d, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr
    code, said = go()
    assert code == 0 and "rules from evil.txt, named in the profile" in said
    code, said = go("--write")
    assert code == 2 and "--rules evil.txt" in said and (d / "c.md").read_text() == "We are not liable for it.\n"
    assert go("--write", "--rules", "evil.txt")[0] == 0 and (d / "c.md").read_text() == "We are liable for it.\n"


def test_long_runs_take_no_time():
    import time
    rules = ss.parse_rules(ss.DEFAULT_RULES) + ss.tell_rules()
    ticks = "".join("`" * (i % 300 + 1) + "a" for i in range(900))
    for text in ("a-a-a-" * 20000, "](" * 100000, "# a" + " " * 60000 + "b", "red, green, %s blue\n" % "and" * 6000, ticks):
        start = time.time()
        ss.find(text, rules)
        ss.style_check([("x", text)])
        assert time.time() - start < 15, text[:20]


def test_control_codes_are_written_out():
    p = _file("We utilize \x1b[2J‮it.\n")
    code, said = _cli("apply", p)
    assert code == 0 and "\x1b" not in said and "‮" not in said and "\\x1b" in said


# Script sweep of 2 Jan 2027: each of these gave a wrong answer that looked right.
def test_an_empty_status_does_not_borrow_the_next_line():
    assert not ss.is_published("---\nstatus:\ntitle: How we went live\n---\nx\n")
    assert not ss.is_published("---\r\nstatus: \r\ntitle: Sent\r\n---\r\nx\r\n")
    for text in ("---\nstatus:\n  published\n---\n", "---\nstatus:\n- live\n---\n", "---\nstatus:live\n---\n", "---\ntitle: a\nstatus: \"Posted\"\n---\n"):
        assert ss.is_published(text), text


def test_a_removed_filler_leaves_no_space_before_a_mark():
    fix = lambda t: ss.fix_text(t, RULES)  # noqa: E731
    assert fix("We won at the end of the day. Next!") == "We won. Next!"
    assert fix("We won, at the end of the day.") == "We won."
    assert fix("But at the end of the day, we ship.") == "But, we ship."
    assert fix("We won at the end of the day\nand left.") == "We won \nand left."


def test_two_csv_columns_with_one_name_are_never_mixed_up():
    import tempfile
    p = pathlib.Path(tempfile.mkdtemp()) / "d.csv"
    was = "text,note,note,status\nWe utilize it,first,second,draft\n"
    p.write_text(was, encoding="utf-8")
    code, said = _cli("apply", p, "--write")
    assert code == 2 and "two columns" in said and p.read_text(encoding="utf-8") == was, said
    p.write_text("text,,,status\nWe utilize it,,,draft\n\nWe utilize it\n", encoding="utf-8")
    assert _cli("apply", p, "--write")[0] == 0 and p.read_text(encoding="utf-8").startswith("text,,,status\nWe use it,,,draft\n")


def _numbers(text):
    return [x[0] for _, k, x in ss.style_check([("n.md", text)]) if k == "numeral under 10"]


def test_numerals_with_a_unit_or_in_a_date_stay():
    assert _numbers("It needs 5 GB, 3 ms, 2 kg and $5. We met on 5 May 2026, January 5, 2026 and 7 March.") == []
    assert _numbers("1. First\n2) Second\n## 3. Third\n> 4. Fourth\n- 5. Fifth\nVersion 1.5 costs 5,000.") == []
    assert _numbers("We hired 5. They took 3, then 4 more. Marketing 6 and (7) gigs for 8 msgs.") == list("534678")


def test_bullets_headings_and_code_are_no_long_sentence():
    long = lambda t: [x for _, k, x in ss.style_check([("l.md", t)], numbers="off", headings="off") if k == "long sentence"]  # noqa: E731
    bullets = "".join(f"{mark} one short item here\n" for mark in ("-", "*", "+", "1.", "2)") * 4)
    assert long("# A list\n" + bullets) == []
    assert long("---\ntitle: a\n" + "key: some words here\n" * 12 + "---\n\n```\n" + "code here " * 40 + "\n```\n| a | b |\n") == []
    assert long("# A heading\nIt " + "goes on\nand " * 20 + "stops.\n")[0].startswith("62 words: It goes on and")
    assert long("- " + "word " * 31)[0].startswith("32 words: - word")


def test_a_joined_spelling_is_seen_in_any_order():
    for pair in (("Send an email.", "Send an e-mail."), ("Send an e-mail.", "Send an email.")):
        found = ss.style_check([("a", pair[0]), ("b", pair[1])])
        assert [x for _, _, x in found] == ["e-mail vs email"], found
