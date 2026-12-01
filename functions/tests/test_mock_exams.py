import sys
import threading
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mock_exams as mx  # noqa: E402
import mock_exams_writer as mw  # noqa: E402
from generator import Review, ReviewedAnswer  # noqa: E402
from schema import Check, GeneratedDeck, GeneratedQuestion, SolutionStep  # noqa: E402


def test_modules_have_the_real_question_counts():
    for exam in mx.EXAMS:
        for key in mx.MODULES:
            plan = mx.module_plan(exam, key)
            assert sum(n for _, _, n in plan) == mx.module_count(key), (exam, key)
    assert mx.module_count("rw1") == 27 and mx.module_count("m2h") == 22
    assert mx.module_seconds("rw2") == 32 * 60 and mx.module_seconds("m1") == 35 * 60


def test_layout_matches_the_published_test():
    sat, psat = mx.layout("sat"), mx.layout("psat")
    assert sat["totalQuestions"] == 98 and sat["totalMinutes"] == 134
    assert sat["totalRange"] == [400, 1600] and psat["totalRange"] == [320, 1520]


def test_rw_domains_are_close_to_the_published_shares():
    plan = mx.module_plan("sat", "rw1")
    share = {}
    for d, _, n in plan:
        share[d] = share.get(d, 0) + n / 27
    assert abs(share["Craft and Structure"] - 0.28) < 0.04
    assert abs(share["Expression of Ideas"] - 0.20) < 0.04
    # Domains come in the module's order.
    assert [d for d, _, _ in plan][0] == "Craft and Structure" and plan[-1][1] == "Rhetorical Synthesis"


def test_psat_math_leaves_out_circles_and_leans_on_data():
    for key in ("m1", "m2e", "m2h"):
        assert all(s != "Circles" for _, s, _ in mx.module_plan("psat", key))
    psat = {d: n for d, n in mx.EXAMS["psat"]["mathDomains"]}
    sat = {d: n for d, n in mx.EXAMS["sat"]["mathDomains"]}
    assert psat["Problem-Solving and Data Analysis"] > sat["Problem-Solving and Data Analysis"]
    assert any(s == "Circles" for k in ("m1", "m2e", "m2h") for _, s, _ in mx.module_plan("sat", k))


def test_every_skill_maps_to_its_domain():
    assert mx.domain_of("sat", "Boundaries") == "Standard English Conventions"
    assert mx.domain_of("sat", "Percentages") == "Problem-Solving and Data Analysis"


def test_difficulty_split_adds_up():
    for level in mx.DIFFICULTY_MIX:
        for n in (9, 11, 22, 27):
            assert sum(mx.split_difficulty(n, level).values()) == n
    assert mx.split_difficulty(22, "harder")["Hard"] > mx.split_difficulty(22, "easier")["Hard"]


def test_routing():
    assert mx.route_after(15, 27) == "harder"
    assert mx.route_after(14, 27) == "easier"
    assert mx.module_for("rw2", {"rw": "harder"}) == "rw2h"
    assert mx.module_for("m2", {"rw": "harder"}) == "m2e"
    assert mx.module_for("m1", {}) == "m1"


def test_scores_stay_on_the_scale_and_reward_the_harder_route():
    assert mx.section_score("sat", "harder", 22, 22, 22, 22) == 800
    assert mx.section_score("sat", "easier", 0, 22, 0, 22) == 200
    assert mx.section_score("psat", "harder", 27, 27, 27, 27) == 760
    assert mx.section_score("psat", "easier", 0, 27, 0, 27) == 160
    easy_best = mx.section_score("sat", "easier", 11, 22, 22, 22)
    assert 550 <= easy_best <= 650
    assert mx.section_score("sat", "harder", 13, 22, 11, 22) > mx.section_score("sat", "easier", 11, 22, 11, 22)
    s = mx.scores("sat", {"rw": "harder", "math": "easier"}, {"rw1": 20, "rw2": 20, "m1": 10, "m2": 15},
                  {"rw1": 27, "rw2": 27, "m1": 22, "m2": 22})
    assert s["total"] == s["rw"] + s["math"] and s["total"] % 10 == 0


def test_analysis_finds_strong_and_weak_skills():
    rows = (
        [{"section": "math", "domain": "Algebra", "skill": "Linear functions", "difficulty": "Easy", "correct": True}] * 4
        + [{"section": "rw", "domain": "Standard English Conventions", "skill": "Boundaries", "difficulty": "Hard", "correct": False}] * 3
        + [{"section": "rw", "domain": "Standard English Conventions", "skill": "Boundaries", "difficulty": "Hard", "correct": True}]
        + [{"section": "math", "domain": "Algebra", "skill": "Percentages", "difficulty": "Medium", "correct": False}]
    )
    a = mx.analysis(rows)
    assert [s["name"] for s in a["strong"]] == ["Linear functions"]
    assert [s["name"] for s in a["weak"]] == ["Boundaries"]  # Percentages has too few questions to judge
    assert a["skills"][0]["pct"] == 0 and a["questions"] == 9
    assert {d["name"]: d["pct"] for d in a["domains"]}["Standard English Conventions"] == 25


def test_split_and_share_cover_every_slot():
    plan = mx.module_plan("sat", "m1")
    chunks = mw._split(plan, 2)
    assert [sum(n for _, _, n in c) for c in chunks] == [11, 11]
    mixes = mw._share(mx.split_difficulty(22, "mixed"), [11, 11])
    assert [sum(m.values()) for m in mixes] == [11, 11]
    assert sum(mw._share(5, [11, 11])) == 5
    assert [sum(n for _, _, n in c) for c in mw._split(mx.module_plan("sat", "rw1"), 3)] == [9, 9, 9]


def _rw(skill, answer="B", passage="word " * 40):
    return mw.RWQuestion(passage=passage, question="Which choice?", choices=["A", "B", "C", "D"], answer_choice=answer,
                         skill=skill, difficulty="Medium", explanation="Because.")


class RWClient:
    """Writes each Reading and Writing part from the skills its prompt asks for, and reviews by agreeing with the key
    except for questions whose passage says 'disputed'."""

    def __init__(self):
        self.lock, self.prompts = threading.Lock(), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kw):
        content = kw["messages"][0]["content"]
        with self.lock:
            self.prompts.append(content)
        if kw["output_format"] is Review:
            import json

            items = json.loads(content[content.index("["):])
            return SimpleNamespace(stop_reason="end_turn", parsed_output=Review(answers=[
                ReviewedAnswer(number=it["number"], choice="A" if "disputed" in it["question"] else "B", problem="")
                for it in items]))
        if "failed a review" in content:
            return SimpleNamespace(stop_reason="end_turn", parsed_output=mw.RWSet(questions=[_rw("Boundaries")]))
        qs = []
        for line in content.splitlines():
            if line.startswith("- ") and " on " in line:
                n, rest = line[2:].split(" on ", 1)
                skill = rest.rsplit(" (", 1)[0]
                qs += [_rw(skill, passage=("disputed " if skill == "Boundaries" and i == 0 else "") + "word " * 40) for i in range(int(n))]
        return SimpleNamespace(stop_reason="end_turn", parsed_output=mw.RWSet(questions=qs))


def test_reading_and_writing_module_is_written_reviewed_and_ordered():
    client = RWClient()
    result = mw.write_rw("sat", "rw1", client)
    assert len(result.questions) == 27 and result.dropped == 0
    skills = [q["skill"] for q in result.questions]
    assert skills[0] == "Words in Context" and skills[-1] == "Rhetorical Synthesis"
    assert all(q["domain"] and q["type"] == "choice" and q["passage"] for q in result.questions)
    assert any("failed a review" in p for p in client.prompts)
    assert all("Never copy" in p for p in client.prompts if "Write exactly" in p)


def _math_q(concept, difficulty, numeric=False):
    if numeric:
        return GeneratedQuestion(
            prompt="What is x?", math="2x = 6", type="numeric", choices=[], answer_values=[3], answer_choice="",
            answer_display="3", tolerance=0, concept=concept, difficulty=difficulty,
            steps=[SolutionStep(description="d", expression="e")], check=Check(kind="solve", expression="2*x = 6", variable="x", domain="real"))
    return GeneratedQuestion(
        prompt="Which equation?", math="", type="choice", choices=["y = x", "y = 2x", "y = 3x", "y = 4x"], answer_values=[],
        answer_choice="y = 2x", answer_display="y = 2x", tolerance=0, concept=concept, difficulty=difficulty,
        steps=[SolutionStep(description="d", expression="e")], check=Check(kind="none", expression="", variable="", domain="real"))


class MathClient:
    def __init__(self):
        self.lock, self.prompts = threading.Lock(), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def _parse(self, **kw):
        content = kw["messages"][0]["content"]
        with self.lock:
            self.prompts.append(content)
        if kw["output_format"] is Review:
            import json

            items = json.loads(content[content.index("["):])
            return SimpleNamespace(stop_reason="end_turn", parsed_output=Review(answers=[
                ReviewedAnswer(number=it["number"], choice="y = 2x", problem="") for it in items]))
        qs = []
        diffs = ["Hard", "Easy", "Medium"]
        for line in content.splitlines():
            if line.startswith("- ") and " on " in line:
                n, rest = line[2:].split(" on ", 1)
                skill = rest.rsplit(" (", 1)[0]
                qs += [_math_q(skill, diffs[len(qs) % 3], numeric=len(qs) % 4 == 0) for _ in range(int(n))]
        return SimpleNamespace(stop_reason="end_turn", parsed_output=GeneratedDeck(title="t", topics=[], questions=qs))


def test_math_module_mixes_typed_answers_and_orders_by_difficulty():
    client = MathClient()
    result = mw.write_math("psat", "m2h", client)
    assert len(result.questions) == 22 and result.dropped == 0
    order = [mw.DIFFICULTY_ORDER[q["difficulty"]] for q in result.questions]
    assert order == sorted(order)
    assert any(q["type"] == "numeric" for q in result.questions)
    assert all(q["domain"] for q in result.questions)
    briefs = [p for p in client.prompts if "Write exactly" in p]
    assert len(briefs) == 2 and all("student-produced responses" in p and "Never copy" in p for p in briefs)
