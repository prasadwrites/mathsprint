"""SAT and PSAT mock tests: the test layout, module plans, adaptive routing, score estimates and strong/weak areas.

Follows the digital SAT and PSAT/NMSQT (also PSAT 10) as published by the College Board:
- Reading and Writing: two modules of 27 questions, 32 minutes each. Math: two modules of 22 questions, 35 minutes
  each. A 10-minute break between the sections.
- Multistage adaptive: everyone takes the same first module of a section; how they do on it decides whether their
  second module is the easier or the harder one.
- Reading and Writing domains (share of questions): Craft and Structure ~28%, Information and Ideas ~26%, Standard
  English Conventions ~26%, Expression of Ideas ~20%. Short passages, one question each, grouped by domain.
- Math domains: SAT Algebra ~35%, Advanced Math ~35%, Problem-Solving and Data Analysis ~15%, Geometry and
  Trigonometry ~15%. PSAT/NMSQT ~35%, ~32.5%, ~20%, ~12.5%, without circles. About 25% of math questions are
  student-produced responses (typed answers).
- Score scales: SAT 400-1600 (each section 200-800); PSAT/NMSQT 320-1520 (each section 160-760).

Approximations, said in the app too: every question counts (the real test has 2 unscored pretest questions per
module), and the score is an estimate from the right-answer counts in each module and the route taken, not the
College Board's item response theory scoring.

Plain Python so it can be tested without Firebase; main.py does the Firestore reads and writes, and mock_writer.py
has Claude write the questions.
"""

from __future__ import annotations

import math

# --- The tests ---------------------------------------------------------------------------------------------------

RW_DOMAINS = [
    # (domain, [(skill, questions per module)]) in the order they appear in a module.
    ("Craft and Structure", [("Words in Context", 4), ("Text Structure and Purpose", 2), ("Cross-Text Connections", 1)]),
    ("Information and Ideas", [("Central Ideas and Details", 2), ("Command of Evidence: Textual", 2),
                               ("Command of Evidence: Quantitative", 1), ("Inferences", 2)]),
    ("Standard English Conventions", [("Boundaries", 4), ("Form, Structure, and Sense", 3)]),
    ("Expression of Ideas", [("Transitions", 3), ("Rhetorical Synthesis", 3)]),
]

MATH_SKILLS = {
    "Algebra": [
        "Linear equations in one variable", "Linear functions", "Linear equations in two variables",
        "Systems of two linear equations in two variables", "Linear inequalities in one or two variables",
    ],
    "Advanced Math": [
        "Nonlinear functions", "Nonlinear equations in one variable and systems of equations in two variables",
        "Equivalent expressions",
    ],
    "Problem-Solving and Data Analysis": [
        "Ratios, rates, proportional relationships, and units", "Percentages",
        "One-variable data: distributions and measures of center and spread", "Two-variable data: models and scatterplots",
        "Probability and conditional probability", "Inference from sample statistics and margin of error",
        "Evaluating statistical claims: observational studies and experiments",
    ],
    "Geometry and Trigonometry": [
        "Area and volume", "Lines, angles, and triangles", "Right triangles and trigonometry", "Circles",
    ],
}

EXAMS = {
    "sat": {
        "name": "SAT",
        "fullName": "SAT",
        "level": "11th and 12th grade (SAT)",
        "section": (200, 800),
        # Questions per math module by domain: 8/8/3/3 of 22, about 36/36/14/14%.
        "mathDomains": [("Algebra", 8), ("Advanced Math", 8), ("Problem-Solving and Data Analysis", 3), ("Geometry and Trigonometry", 3)],
        "excludedSkills": [],
    },
    "psat": {
        "name": "PSAT",
        "fullName": "PSAT/NMSQT and PSAT 10",
        "level": "10th and 11th grade (PSAT/NMSQT and PSAT 10)",
        "section": (160, 760),
        # 8/7/4/3 of 22, about 36/32/18/14%.
        "mathDomains": [("Algebra", 8), ("Advanced Math", 7), ("Problem-Solving and Data Analysis", 4), ("Geometry and Trigonometry", 3)],
        # Circles are assessed only on the SAT.
        "excludedSkills": ["Circles"],
    },
}

SECTIONS = {
    "rw": {"name": "Reading and Writing", "questions": 27, "minutes": 32},
    "math": {"name": "Math", "questions": 22, "minutes": 35},
}
BREAK_MINUTES = 10
# Seconds allowed after a module's clock runs out for its answers to arrive (a slow phone, a dropped connection).
GRACE_SEC = 90

# The modules each test is built with: the first module of each section, then an easier and a harder second module.
MODULES = {
    "rw1": {"section": "rw", "number": 1, "level": "mixed"},
    "rw2e": {"section": "rw", "number": 2, "level": "easier"},
    "rw2h": {"section": "rw", "number": 2, "level": "harder"},
    "m1": {"section": "math", "number": 1, "level": "mixed"},
    "m2e": {"section": "math", "number": 2, "level": "easier"},
    "m2h": {"section": "math", "number": 2, "level": "harder"},
}
# The order a student takes them in: stage -> (first module, or the routed second module).
STAGES = ["rw1", "rw2", "m1", "m2"]
STAGE_SECTION = {"rw1": "rw", "rw2": "rw", "m1": "math", "m2": "math"}

# Questions per difficulty in a module: (Easy, Medium, Hard).
DIFFICULTY_MIX = {"mixed": (0.33, 0.37, 0.30), "easier": (0.50, 0.38, 0.12), "harder": (0.10, 0.40, 0.50)}
# Share of math questions that are student-produced responses (typed answers, not multiple choice).
SPR_SHARE = 0.25

# Right answers in module 1 at or above this share route the student to the harder module 2.
ROUTE_HARD_AT = 0.55


def is_exam(exam: object) -> bool:
    return exam in EXAMS


def module_count(key: str) -> int:
    return SECTIONS[MODULES[key]["section"]]["questions"]


def module_seconds(stage: str) -> int:
    return SECTIONS[STAGE_SECTION[stage]]["minutes"] * 60


def module_for(stage: str, route: dict) -> str:
    """The module a stage means for this student: rw2 and m2 depend on how module 1 went."""
    if stage in ("rw1", "m1"):
        return stage
    section = STAGE_SECTION[stage]
    level = route.get(section) or "easier"
    return ("rw2" if section == "rw" else "m2") + ("h" if level == "harder" else "e")


def route_after(correct: int, total: int) -> str:
    """'harder' or 'easier': which second module a section's first-module result earns."""
    return "harder" if total and correct >= math.ceil(ROUTE_HARD_AT * total) else "easier"


def split_difficulty(count: int, level: str) -> dict[str, int]:
    """How many Easy, Medium and Hard questions a module of `count` gets, adding up exactly."""
    shares = DIFFICULTY_MIX[level]
    raw = [s * count for s in shares]
    out = [int(r) for r in raw]
    # Hand out what rounding down left over to the biggest remainders.
    for i in sorted(range(3), key=lambda i: raw[i] - out[i], reverse=True)[: count - sum(out)]:
        out[i] += 1
    return dict(zip(("Easy", "Medium", "Hard"), out))


def _spread(skills: list[str], n: int, offset: int) -> list[tuple[str, int]]:
    """n questions shared round-robin over skills, starting at offset, so different modules lean on different skills."""
    counts: dict[str, int] = {}
    for k in range(n):
        s = skills[(offset + k) % len(skills)]
        counts[s] = counts.get(s, 0) + 1
    return [(s, counts[s]) for s in skills if s in counts]


_OFFSETS = {"m1": 0, "m2e": 1, "m2h": 2, "rw1": 0, "rw2e": 1, "rw2h": 2}


def module_plan(exam: str, key: str) -> list[tuple[str, str, int]]:
    """(domain, skill, questions) for one module, in the order the module presents its domains."""
    section = MODULES[key]["section"]
    if section == "rw":
        return [(d, s, n) for d, skills in RW_DOMAINS for s, n in skills]
    e = EXAMS[exam]
    plan = []
    for domain, n in e["mathDomains"]:
        skills = [s for s in MATH_SKILLS[domain] if s not in e["excludedSkills"]]
        plan += [(domain, s, c) for s, c in _spread(skills, n, _OFFSETS[key] * 2)]
    return plan


def spr_count(key: str) -> int:
    """Student-produced response (typed answer) questions in a math module; none in Reading and Writing."""
    return round(SPR_SHARE * module_count(key)) if MODULES[key]["section"] == "math" else 0


def domain_of(exam: str, skill: str) -> str:
    for d, skills in RW_DOMAINS:
        if any(s == skill for s, _ in skills):
            return d
    for d, skills in MATH_SKILLS.items():
        if skill in skills:
            return d
    return ""


def layout(exam: str) -> dict:
    """What the app shows before a test: sections, modules, timing and the score scale."""
    e = EXAMS[exam]
    lo, hi = e["section"]
    return {
        "exam": exam,
        "examName": e["fullName"],
        "sections": [{"id": k, **v} for k, v in SECTIONS.items()],
        "breakMinutes": BREAK_MINUTES,
        "sectionRange": [lo, hi],
        "totalRange": [2 * lo, 2 * hi],
        "totalQuestions": 2 * sum(s["questions"] for s in SECTIONS.values()),
        "totalMinutes": 2 * sum(s["minutes"] for s in SECTIONS.values()),  # testing time; the break is extra
    }


# --- Scores ------------------------------------------------------------------------------------------------------

def section_score(exam: str, route: str, right1: int, total1: int, right2: int, total2: int) -> int:
    """An estimated section score from the right answers in each module and which second module was taken.

    The harder second module is worth more: its floor is above the easier module's, and only it reaches the top of
    the scale. The easier route tops out a little above the middle of the scale, as on the real test."""
    lo, hi = EXAMS[exam]["section"]
    p1 = right1 / total1 if total1 else 0.0
    p2 = right2 / total2 if total2 else 0.0
    if route == "harder":
        ability = 0.5 * p1 + 0.5 * (0.35 + 0.65 * p2)
    else:
        ability = 0.5 * p1 + 0.5 * 0.85 * p2
    ability = max(0.0, min(1.0, ability))
    return int(round((lo + (hi - lo) * ability) / 10) * 10)


def scores(exam: str, route: dict, right: dict[str, int], totals: dict[str, int]) -> dict:
    """Section and total scores for a finished test. `right` and `totals` are keyed by stage (rw1, rw2, m1, m2)."""
    rw = section_score(exam, route.get("rw", "easier"), right.get("rw1", 0), totals.get("rw1", 0), right.get("rw2", 0), totals.get("rw2", 0))
    m = section_score(exam, route.get("math", "easier"), right.get("m1", 0), totals.get("m1", 0), right.get("m2", 0), totals.get("m2", 0))
    return {"rw": rw, "math": m, "total": rw + m}


# --- Strong and weak areas ---------------------------------------------------------------------------------------

STRONG_AT = 0.8
WEAK_BELOW = 0.6
MIN_FOR_VERDICT = 3  # questions on a skill before it's called strong or weak


def tally(rows: list[dict]) -> dict:
    """Right and total by section, domain and skill. Each row is one answered question:
    {section, domain, skill, difficulty, correct}."""
    out: dict = {"sections": {}, "domains": {}, "skills": {}, "difficulty": {}}
    for r in rows:
        ok = 1 if r.get("correct") else 0
        for group, key in (("sections", r.get("section")), ("domains", r.get("domain")), ("skills", r.get("skill")), ("difficulty", r.get("difficulty"))):
            if not key:
                continue
            t = out[group].setdefault(key, {"right": 0, "total": 0})
            t["right"] += ok
            t["total"] += 1
        if r.get("skill"):
            out["skills"][r["skill"]].setdefault("domain", r.get("domain", ""))
            out["skills"][r["skill"]].setdefault("section", r.get("section", ""))
        if r.get("domain"):
            out["domains"][r["domain"]].setdefault("section", r.get("section", ""))
    return out


def analysis(rows: list[dict]) -> dict:
    """Domains and skills with their accuracy, plus the strongest and weakest skills, for the student's page."""
    t = tally(rows)

    def listed(group: str) -> list[dict]:
        items = [{"name": k, **v, "pct": round(100 * v["right"] / v["total"]) if v["total"] else 0} for k, v in t[group].items()]
        return sorted(items, key=lambda x: (x["pct"], -x["total"], x["name"]))

    skills = listed("skills")
    judged = [s for s in skills if s["total"] >= MIN_FOR_VERDICT]
    weak = [s for s in judged if s["pct"] < WEAK_BELOW * 100][:5]
    strong = [s for s in reversed(judged) if s["pct"] >= STRONG_AT * 100][:5]
    return {
        "sections": listed("sections"),
        "domains": listed("domains"),
        "skills": skills,
        "difficulty": [{"name": d, **t["difficulty"][d]} for d in ("Easy", "Medium", "Hard") if d in t["difficulty"]],
        "strong": strong,
        "weak": weak,
        "questions": len(rows),
    }
