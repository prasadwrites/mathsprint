import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import more_questions  # noqa: E402
import teacher_exams  # noqa: E402
from generator import DeckRequest, _initial_prompt, existing_lines  # noqa: E402


def test_room_follows_the_plans_questions_per_deck():
    assert more_questions.room({"plan": "free"}, False, 12) == (8, 20)
    assert more_questions.room({"plan": "free"}, False, 25) == (0, 20)
    assert more_questions.room({"plan": "pro"}, False, 100) == (20, 120)
    assert more_questions.room({"plan": "free"}, True, 150) == (50, 200)


def test_count_is_kept_inside_the_room_left():
    assert more_questions.count_to_add(15, 8) == 8
    assert more_questions.count_to_add(0, 8) == 1
    assert more_questions.count_to_add("x", 30) == more_questions.DEFAULT_ADD


def test_settings_come_from_the_deck():
    s = more_questions.settings({
        "topic": "Related rates", "level": "AP Calculus BC", "difficulty": "Hard", "notes": "Word problems",
        "subject": "Math", "choicesOnly": True, "topics": ["Ladders", "Cones"], "title": "Rates",
    }, 5)
    assert s == {
        "topic": "Related rates", "count": 5, "difficulty": "Hard", "level": "AP Calculus BC", "notes": "Word problems",
        "subject": "Math", "choices_only": True, "topics": ["Ladders", "Cones"],
    }
    req = DeckRequest(**s, existing=["Find dh/dt when..."])
    prompt = _initial_prompt(req)
    assert "Related rates" in prompt and "Hard" in prompt and "Word problems" in prompt
    assert "every question a 'choice' question" in prompt
    assert "don't repeat" in prompt and "- Find dh/dt when..." in prompt and "Ladders, Cones" in prompt


def test_old_decks_get_sensible_defaults():
    s = more_questions.settings({"title": "Quadratics"}, 3)
    assert s["topic"] == "Quadratics" and s["difficulty"] == "Medium" and s["level"] == "High school or college"
    assert s["subject"] == "Math" and not s["choices_only"]


def test_teacher_exam_decks_keep_their_category():
    exam = next(iter(teacher_exams.EXAMS))
    one = more_questions.settings({"topic": "x", "certExam": exam, "certFocus": 0}, 6)
    assert one["exam_plan"] == teacher_exams.plan(exam, 0, 6) and len(one["exam_plan"]) == 1
    assert one["exam"] == teacher_exams.brief(exam)
    mixed = more_questions.settings({"topic": "x", "certExam": exam}, 10)
    assert sum(n for _, _, n in mixed["exam_plan"]) == 10


def test_existing_lines_are_short_and_skip_blanks():
    lines = existing_lines([{"prompt": "Solve", "math": "x² = 4"}, {"prompt": ""}, {"prompt": "a " * 200}])
    assert lines[0] == "Solve x² = 4" and len(lines) == 2 and len(lines[1]) == 161
