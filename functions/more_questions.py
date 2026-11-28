"""Adding a batch of Claude-written questions to a deck that already exists (add_ai_questions in main.py).

The new questions are written with the settings the deck was made with (subject, topic, level, difficulty, the
student's extra instructions, multiple choice only, a teacher exam's content categories) and checked the same way as a
new deck's. They go on the end of the deck. It's still one deck, so nothing is taken from the plan's deck count, but
the deck can't grow past the plan's questions-per-deck limit.

A deck made from a PDF was written from Claude's reading of it, and the PDF itself was never kept. The owner can
upload it again so the new questions follow it as closely as the first ones; without it, they're written from the
deck's topic, topics and current questions.

Plain Python so it can be tested without Firebase; main.py does the Firestore reads and writes.
"""

from __future__ import annotations

import accounts
import subjects
import teacher_exams

MIN_ADD = 1
DEFAULT_ADD = 10
# The biggest deck any plan builds (and editing.MAX_QUESTIONS, the most a deck can hold).
MAX_QUESTIONS = accounts.MAX_QUESTIONS
DIFFICULTIES = {"Easy", "Medium", "Hard", "Mixed"}


def room(account: dict, admin: bool, have: int) -> tuple[int, int]:
    """(how many more questions this deck can take, the most it can have) on the caller's plan."""
    most = MAX_QUESTIONS if admin else min(MAX_QUESTIONS, accounts.plan_for(account).max_questions)
    return max(0, most - have), most


def count_to_add(given: object, left: int) -> int:
    try:
        n = int(given)
    except (TypeError, ValueError):
        n = DEFAULT_ADD
    return max(MIN_ADD, min(left, n))


def settings(deck: dict, count: int) -> dict:
    """The DeckRequest fields for `count` more questions, taken from the deck as it was made."""
    subject = subjects.of(deck)
    out = {
        "topic": str(deck.get("topic") or deck.get("title") or "").strip()[:200],
        "count": count,
        "difficulty": deck.get("difficulty") if deck.get("difficulty") in DIFFICULTIES else "Medium",
        "level": str(deck.get("level") or "").strip()[:80] or "High school or college",
        "notes": str(deck.get("notes") or "").strip()[:600],
        "subject": subject,
        "choices_only": bool(deck.get("choicesOnly")),
        "topics": [str(t) for t in deck.get("topics") or [] if str(t).strip()][:8],
    }
    exam = deck.get("certExam")
    if teacher_exams.is_exam(exam):
        out["subject"] = subjects.DEFAULT
        out["exam"] = teacher_exams.brief(exam)
        out["exam_plan"] = teacher_exams.plan(exam, deck.get("certFocus"), count)
    return out

