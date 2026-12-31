"""Every bad sentence must be found and no clean one flagged. All sentences are invented."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills/copy-editor-agent/scripts"))
import slop_sweep as ss  # noqa: E402

RULES = ss.parse_rules(ss.DEFAULT_RULES) + ss.tell_rules()
BAD = [
    ("fake contrast", "It isn't just a task, it's a journey."), ("fake contrast", "Our app is not just a planner. It is a coach."),
    ("fake contrast", "This is not about speed. It's about trust."), ("fake contrast", "It not only saves time but also builds trust."),
    ("fake contrast", "No forms. No calls. Just results."), ("fancy verb", "The dashboard serves as a hub for the team."),
    ("fancy verb", "The tool stands as the answer to all of this."), ("unnamed", "Experts say that habits form early."),
    ("unnamed", "Studies show that people read less."), ("unnamed", "Research suggests a better way."),
    ("pointing back", "We hired two people. This highlights our commitment to care."), ("pointing back", "It underscores the need for calm."),
    ("trailing", "The shop opened on Monday, highlighting the brand's reach in the north."),
    ("trailing", "We added a filter, thereby empowering teams to do more."), ("borrowed", "Email plays a vital role in sales."),
    ("borrowed", "The release marks a significant milestone for us."), ("scene", "In a world where time is short, focus wins."),
    ("scene", "In today's competitive digital landscape, speed counts."), ("assistant", "Great question! The answer is short."),
    ("assistant", "I hope this helps."), ("assistant", "Here's the polished version of your post:"),
    ("hype", "A robust platform for vibrant teams."), ("hype", "Unlock growth with one click."), ("stiff", "It rained. Moreover, it was cold."),
    ("staged", "The result? More orders."), ("everybody", "Whether you're a founder or a freelancer, start here."),
    ("fog", "The future of work is here."), ("summary", "Overall, the tool is good."), ("placeholder", "Hello [Your Name], welcome."),
    ("label bullets", "- **Speed:** it is fast\n- **Trust:** it is safe\n- **Care:** it is kind\n"),
]
CLEAN = [
    "It is not ready, so we ship on Friday.", "The price is not only for new customers.", "No parking on Sunday.",
    "She serves on the board.", "He works as a nurse.", "The studies show a drop of 4 points in Table 2.", "Our research says no.",
    "Two experts read the draft.", "This works on a phone.", "That is the invoice from May.", "This shows the total for each week.",
    "The bus left early, leaving nine people behind.", "He sat by the window, reading.", "She plays a part in the school show.",
    "We marked a line on the floor.", "In a house where nobody cooks, the oven is a cupboard.", "Good question for Anna: who pays?",
    "Unlock the door with the blue key.", "We used robust standard errors.", "Additionally insured drivers are listed.",
    "What was the result of the test?", "Are you a member or a guest?", "The future of the shop is unclear.",
    "The overall cost is 40 euros.", "See [your account](https://example.com) for the bill.",
    "- **Note:** close the lid\n- plain line\n- another line\n", "I moved the meeting to Tuesday because Ravi is away.",
    "You pay when the parcel arrives.", "The heating failed twice in January, so we changed the pump.", "Whether it rains or not, we open at nine.",
]


def tells(text):
    return [h["rule"] for h in ss.find(text, RULES) if h["rule"].startswith("tell: ")]


def test_every_bad_sentence_is_found_with_its_name():
    missed = [(n, t) for n, t in BAD if not any(n in r for r in tells(t))]
    assert not missed, missed


def test_no_clean_sentence_is_flagged():
    wrong = [(t, tells(t)) for t in CLEAN if ss.find(t, RULES)]
    assert not wrong, wrong


def test_a_pattern_over_a_line_end_a_curly_mark_and_a_link():
    assert tells("It isn’t just a task,\nit’s a journey.")
    assert "\n" not in ss.find("Experts\nsay so.", RULES)[0]["match"]
    assert all(h["kept"] for h in ss.find("See `Experts say` here.", RULES))


def test_one_place_gives_one_hit():
    assert len(ss.find("In today's fast-paced world, we rest.", RULES)) == 1
    assert len(ss.find("This underscores the need for calm.", RULES)) == 1


def test_a_pattern_never_changes_text():
    for _, t in BAD:
        assert ss.fix_text(t, ss.tell_rules()) == t


def test_the_switch_and_only_rules():
    import contextlib
    import io
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "a.md").write_text("Experts say so.\n")
    (d / "r.txt").write_text("banana\n")
    for args, want in (([], 1), (["--no-tells"], 0), (["--rules", str(d / "r.txt"), "--only-rules"], 0)):
        with contextlib.redirect_stdout(io.StringIO()):
            assert ss.main(["scan", str(d / "a.md"), "--fail", "--profile", "none", *args]) == want, args
