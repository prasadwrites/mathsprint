"""Claude writes the questions for one module of an SAT or PSAT mock test (see mock_exams.py for the layout).

Math modules go through the usual deck pipeline (generator.py): every computation gets a SymPy check, and a
multiple-choice question whose options aren't numbers (equations, expressions, statements) is answered again by a
second Claude call without the key. Reading and Writing questions are all multiple choice on a short passage, so
each is answered again the same way, and any the reviewer disagrees with is rewritten (twice at most).

Every question is original: the instructions forbid copying or paraphrasing real College Board test items.
"""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import List, Literal

import anthropic
from pydantic import BaseModel, Field

import mock_exams as mx
from credit import METER
from generator import MODEL, MAX_REPAIR_ROUNDS, DeckRequest, GenerationError, _generate_part, _review, api_error
from schema import Check, GeneratedQuestion, SolutionStep

log = logging.getLogger(__name__)

ORIGINAL = (
    "Write entirely original questions in the style of the digital {exam}. Never copy, paraphrase or closely imitate "
    "real College Board test items, official practice tests or published passages, and never mention the College Board."
)


@dataclass
class ModuleResult:
    questions: list[dict] = field(default_factory=list)  # Firestore documents, in module order
    dropped: int = 0


DIFFICULTY_ORDER = {"Easy": 0, "Medium": 1, "Hard": 2}


# --- Math --------------------------------------------------------------------------------------------------------

def _math_brief(exam: str, key: str, plan: list[tuple[str, str, int]], count: int, mix: dict[str, int], spr: int) -> str:
    e = mx.EXAMS[exam]
    lines = [
        ORIGINAL.format(exam=e["fullName"]),
        f"Write exactly {count} questions for one Math module of a {e['fullName']} practice test ({e['level']}).",
        f"This is {'the first module (everyone takes it)' if _level(key) == 'mixed' else 'the ' + _level(key) + ' second module'}.",
        f"Difficulty: exactly {mix['Easy']} Easy, {mix['Medium']} Medium and {mix['Hard']} Hard, as `difficulty`.",
        "Cover these skills with exactly these numbers of questions, and set each question's `concept` to the skill "
        "name exactly as written:",
        *[f"- {n} on {skill} ({domain})" for domain, skill, n in plan],
        f"Make exactly {spr} of them student-produced responses: 'numeric' questions whose answer is one number the "
        "student types (an integer, a decimal or a fraction such as 7/2; never a root, π or a point). Their prompt says "
        "what to enter, e.g. 'What is the value of x?'. The rest are 'choice' questions with exactly four options.",
        "Write in the SAT's voice: concise, realistic contexts (science, economics, everyday data), US units and "
        "spelling, no trick wording. A calculator is allowed on every question.",
        "Options of a choice question may be numbers, equations, expressions or short statements. When they are "
        "numbers, the `check` computes the answer with SymPy as usual. When they aren't (which equation models the "
        "situation, which expression is equivalent, which statement is true), the check has kind 'none' with "
        "expression '' and variable '', answer_values [], and another reviewer answers it again without the key, so "
        "exactly one option must be correct.",
        "Add a figure to each question about a graph or scatterplot and a diagram to each question about a shape; "
        "leave both '' for the rest. Data a question needs (a small table, a list of values) goes in the prompt as text.",
        "Keep `steps` short: two to four steps explaining the answer.",
    ]
    return "\n".join(lines)


def _level(key: str) -> str:
    return mx.MODULES[key]["level"]


def _split(plan: list[tuple[str, str, int]], parts: int) -> list[list[tuple[str, str, int]]]:
    """Shares a module's skill slots over parts that are written side by side."""
    slots = [(d, s) for d, s, n in plan for _ in range(n)]
    size = -(-len(slots) // parts)
    out = []
    for i in range(0, len(slots), size):
        chunk: list[tuple[str, str, int]] = []
        for d, s in slots[i : i + size]:
            if chunk and chunk[-1][1] == s:
                chunk[-1] = (d, s, chunk[-1][2] + 1)
            else:
                chunk.append((d, s, 1))
        out.append(chunk)
    return out


def _share(total: dict[str, int] | int, sizes: list[int]):
    """Splits a count (or Easy/Medium/Hard counts) over parts in proportion to their sizes, adding up exactly."""
    if isinstance(total, int):
        out, left = [], total
        for i, n in enumerate(sizes):
            k = left if i == len(sizes) - 1 else round(total * n / sum(sizes))
            k = max(0, min(k, left, n))
            out.append(k)
            left -= k
        return out
    per = {d: _share(c, sizes) for d, c in total.items()}
    mixes = [{d: per[d][i] for d in total} for i in range(len(sizes))]
    # Make each part's counts add up to its size.
    for m, n in zip(mixes, sizes):
        while sum(m.values()) > n:
            m[max(m, key=m.get)] -= 1
        while sum(m.values()) < n:
            m["Medium"] += 1
    return mixes


def _math_doc(q: GeneratedQuestion, exam: str, key: str) -> dict:
    from figures import diagram_doc, figure_doc

    return {
        "module": key,
        "section": "math",
        "domain": mx.domain_of(exam, q.concept) or "",
        "skill": q.concept,
        "prompt": q.prompt,
        "math": q.math,
        "type": q.type,
        "choices": q.choices,
        "answerValues": q.answer_values,
        "answerChoice": q.answer_choice,
        "answerDisplay": q.answer_display,
        "tolerance": q.tolerance,
        "difficulty": q.difficulty,
        "steps": [s.model_dump() for s in q.steps],
        **({"figure": figure_doc(q.figure)} if q.figure else {}),
        **({"figure": diagram_doc(q.diagram)} if q.diagram else {}),
        **({"pair": True} if q.pair else {}),
    }


def write_math(exam: str, key: str, client: anthropic.Anthropic | None = None, parts: int = 2) -> ModuleResult:
    client = client or anthropic.Anthropic()
    count = mx.module_count(key)
    plan = mx.module_plan(exam, key)
    chunks = _split(plan, parts)
    sizes = [sum(n for _, _, n in c) for c in chunks]
    mixes = _share(mx.split_difficulty(count, _level(key)), sizes)
    sprs = _share(mx.spr_count(key), sizes)
    e = mx.EXAMS[exam]

    def run(i: int):
        req = DeckRequest(
            topic=f"{e['fullName']} Math", count=sizes[i], difficulty="Mixed", level=e["level"], subject="Math",
            exam=f"{e['fullName']} practice test", exam_plan=chunks[i],
            brief=_math_brief(exam, key, chunks[i], sizes[i], mixes[i], sprs[i]),
        )
        try:
            return _generate_part(req, client)
        except GenerationError as err:
            log.warning("math part %d of module %s failed: %s", i + 1, key, err)
            return err

    with ThreadPoolExecutor(max_workers=len(chunks)) as pool:
        results = list(pool.map(run, range(len(chunks))))
    done = [r for r in results if not isinstance(r, Exception)]
    if not done:
        raise results[0]
    questions = [q for r in done for q in r.deck.questions]
    # The SAT puts a math module's questions in order of difficulty, domains mixed.
    questions.sort(key=lambda q: DIFFICULTY_ORDER.get(q.difficulty, 1))
    docs = [_math_doc(q, exam, key) for q in questions]
    return ModuleResult(docs, dropped=max(0, count - len(docs)))


# --- Reading and Writing -----------------------------------------------------------------------------------------

class RWQuestion(BaseModel):
    passage: str = Field(
        description="The passage, 25 to 150 words. Cross-Text Connections: 'Text 1' and 'Text 2' on their own lines, each "
        "followed by its text. Rhetorical Synthesis: one line saying a student took these notes, then 4 to 6 notes, "
        "each on its own line starting with '• '. Boundaries, Form, Structure, and Sense, and Transitions: the text "
        "with one blank written as ______ where the answer goes. Words in Context: one blank, or one word or phrase "
        "the question asks about. Quantitative evidence: the data as a short table in text, one row per line, cells "
        "separated by ' | ', first line the column headings."
    )
    question: str = Field(description="The question, e.g. 'Which choice completes the text with the most logical and precise word or phrase?'")
    choices: List[str] = Field(description="Exactly 4 options, without letters.")
    answer_choice: str = Field(description="The correct option, copied exactly from choices.")
    skill: str = Field(description="The skill tested, exactly as named in the instructions.")
    difficulty: Literal["Easy", "Medium", "Hard"]
    explanation: str = Field(description="Two to four sentences: why the answer is right, and why the most tempting wrong option is wrong.")


class RWSet(BaseModel):
    questions: List[RWQuestion]


RW_SYSTEM = """You write Reading and Writing questions for SAT and PSAT practice tests taken by US high school students.

Each question has one short passage (25 to 150 words) and one four-option multiple-choice question with exactly one
correct answer that follows from the passage and standard English conventions alone. The three wrong options are
plausible but clearly wrong to a careful reader. Passages cover literature, history and social studies, the
humanities and science; write original prose (literary excerpts are your own invention, attributed to a fictional or
long-public-domain author). Use US spelling. Questions use the test's usual wording, for example:
- Words in Context: "Which choice completes the text with the most logical and precise word or phrase?" or
  "As used in the text, what does the word "____" most nearly mean?"
- Text Structure and Purpose: "Which choice best describes the main purpose of the text?" or the function of a sentence.
- Cross-Text Connections: "Based on the texts, how would the author of Text 2 most likely respond to ... in Text 1?"
- Central Ideas and Details: "Which choice best states the main idea of the text?" or a detail.
- Command of Evidence: Textual: "Which quotation/finding would most directly support/weaken the claim?"
- Command of Evidence: Quantitative: "Which choice most effectively uses data from the table to complete the example?"
- Inferences: "Which choice most logically completes the text?"
- Boundaries: punctuation between and within sentences. "Which choice completes the text so that it conforms to
  the conventions of Standard English?"
- Form, Structure, and Sense: verb tense and agreement, pronouns, modifiers, plurals and possessives (same wording).
- Transitions: "Which choice completes the text with the most logical transition?"
- Rhetorical Synthesis: "The student wants to [goal]. Which choice most effectively uses relevant information from
  the notes to accomplish this goal?"
"""


def _rw_prompt(exam: str, key: str, plan: list[tuple[str, str, int]], count: int, mix: dict[str, int]) -> str:
    e = mx.EXAMS[exam]
    return "\n".join([
        ORIGINAL.format(exam=e["fullName"]),
        f"Write exactly {count} questions for one Reading and Writing module of a {e['fullName']} practice test ({e['level']}).",
        f"Difficulty: exactly {mix['Easy']} Easy, {mix['Medium']} Medium and {mix['Hard']} Hard. Harder questions use "
        "denser passages, subtler distinctions between options and less common words.",
        "Cover these skills with exactly these numbers of questions, in this order, and set `skill` to the name exactly as written:",
        *[f"- {n} on {skill} ({domain})" for domain, skill, n in plan],
        "Vary the topics: no two passages on the same subject.",
    ])


def _ask_rw(client: anthropic.Anthropic, prompt: str) -> RWSet:
    try:
        response = client.beta.messages.parse(
            model=MODEL,
            max_tokens=20000,
            system=RW_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
            output_format=RWSet,
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.APIError as e:
        raise api_error(e) from e
    METER.add(response)
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise GenerationError("Claude couldn't write these questions. Try again.")
    return response.parsed_output


def _shape(q: RWQuestion, skills: set[str]) -> str:
    if len(q.choices) != 4 or len(set(c.strip() for c in q.choices)) != 4:
        return "it needs exactly 4 different options"
    if q.answer_choice not in q.choices:
        return "answer_choice is not one of the choices"
    words = len(q.passage.split())
    if words < 15 or words > 220:
        return f"the passage is {words} words; it should be 25 to 150"
    if q.skill not in skills:
        return f"the skill {q.skill!r} isn't one of the skills asked for"
    if not q.explanation.strip():
        return "it has no explanation"
    return ""


def _as_generated(q: RWQuestion) -> GeneratedQuestion:
    """The question in the deck pipeline's shape, so the usual reviewer answers it again without the key."""
    return GeneratedQuestion(
        prompt=f"{q.passage}\n\n{q.question}", math="", type="choice", choices=q.choices, answer_values=[],
        answer_choice=q.answer_choice, answer_display=q.answer_choice, tolerance=0, concept=q.skill,
        difficulty=q.difficulty, steps=[SolutionStep(description=q.explanation, expression="")],
        check=Check(kind="none", expression="", variable="", domain="real"),
    )


def _sort_rw(client, req: DeckRequest, questions: list[RWQuestion], skills: set[str]):
    reasons = [_shape(q, skills) for q in questions]
    ok = [i for i, r in enumerate(reasons) if not r]
    for i, r in zip(ok, _review(client, req, [_as_generated(questions[i]) for i in ok])):
        reasons[i] = r
    return [q for q, r in zip(questions, reasons) if not r], [(q, r) for q, r in zip(questions, reasons) if r]


def _rw_part(client, exam: str, key: str, plan, count: int, mix: dict[str, int]) -> tuple[list[RWQuestion], int]:
    e = mx.EXAMS[exam]
    skills = {s for _, s, _ in plan}
    req = DeckRequest(topic=f"{e['fullName']} Reading and Writing", count=count, difficulty="Mixed", level=e["level"], subject="Reading and Writing")
    draft = _ask_rw(client, _rw_prompt(exam, key, plan, count, mix))
    good, failed = _sort_rw(client, req, draft.questions[:count], skills)
    for _ in range(MAX_REPAIR_ROUNDS):
        if not failed:
            break
        items = [{"question": q.model_dump(), "problem": r} for q, r in failed]
        fixed = _ask_rw(client, (
            ORIGINAL.format(exam=e["fullName"]) + "\n"
            f"These Reading and Writing questions failed a review. Write {len(failed)} corrected or replacement "
            "questions, one for each, on the same skill and at the same difficulty, with exactly one defensible answer.\n\n"
            + json.dumps(items, indent=2, ensure_ascii=False)
        ))
        more, failed = _sort_rw(client, req, fixed.questions[: len(failed)], skills)
        good += more
    return good, len(failed)


def _rw_doc(q: RWQuestion, exam: str, key: str) -> dict:
    return {
        "module": key,
        "section": "rw",
        "domain": mx.domain_of(exam, q.skill),
        "skill": q.skill,
        "passage": q.passage.strip(),
        "prompt": q.question.strip(),
        "math": "",
        "type": "choice",
        "choices": q.choices,
        "answerValues": [],
        "answerChoice": q.answer_choice,
        "answerDisplay": q.answer_choice,
        "tolerance": 0,
        "difficulty": q.difficulty,
        "steps": [{"description": q.explanation.strip(), "expression": ""}],
    }


def write_rw(exam: str, key: str, client: anthropic.Anthropic | None = None, parts: int = 3) -> ModuleResult:
    client = client or anthropic.Anthropic()
    count = mx.module_count(key)
    plan = mx.module_plan(exam, key)
    chunks = _split(plan, parts)
    sizes = [sum(n for _, _, n in c) for c in chunks]
    mixes = _share(mx.split_difficulty(count, _level(key)), sizes)

    def run(i: int):
        try:
            return _rw_part(client, exam, key, chunks[i], sizes[i], mixes[i])
        except GenerationError as err:
            log.warning("reading and writing part %d of module %s failed: %s", i + 1, key, err)
            return err

    with ThreadPoolExecutor(max_workers=len(chunks)) as pool:
        results = list(pool.map(run, range(len(chunks))))
    done = [r for r in results if not isinstance(r, Exception)]
    if not done:
        raise results[0]
    questions = [q for good, _ in done for q in good]
    # Grouped by domain and skill in the module's order, easiest first within each skill, as on the test.
    order = {s: i for i, (_, s, _) in enumerate(plan)}
    questions.sort(key=lambda q: (order.get(q.skill, 99), DIFFICULTY_ORDER.get(q.difficulty, 1)))
    docs = [_rw_doc(q, exam, key) for q in questions]
    return ModuleResult(docs, dropped=max(0, count - len(docs)))


def write_module(exam: str, key: str, client: anthropic.Anthropic | None = None) -> ModuleResult:
    if mx.MODULES[key]["section"] == "rw":
        return write_rw(exam, key, client)
    return write_math(exam, key, client)
