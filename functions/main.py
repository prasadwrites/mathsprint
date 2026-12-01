"""Cloud Functions for MathSprint (Python runtime).

generate_deck         - Claude writes a deck in a subject (from a topic, an uploaded PDF, or both), SymPy checks every math answer
                        (Claude answers other subjects again without the key), the deck is saved to Firestore.
explain_step          - Claude re-explains one solution step in the style the student picks.
admin_set_credit      - Admin only: the Anthropic credit balance shown on console.anthropic.com, so the profile menu can
                        estimate what's left from the cost of every Claude call made since.
get_account           - The signed-in student's plan, usage and status (creates the account on first call).
admin_list_accounts   - Admin only: every sign-in with its plan, usage, status and access code.
admin_update_account  - Admin only: change one account's plan, status or access code, or reset its deck count.
admin_delete_account  - Admin only: delete an account's sign-in, decks, practice history and settings for good.
admin_engagement      - Admin only: everyone ranked by an engagement score, with how far their decks travel (links, plays,
                        finished tests, new accounts), the top quiz links, and one person's usage deck by deck.
request_upgrade       - A student asks the admin for a bigger plan, with an optional note.
list_upgrade_requests - The student's own requests and replies, or every request for the admin.
admin_reply_upgrade   - Admin only: reply to a request, and optionally move the account to the requested plan.
reply_upgrade         - A student writes back on one of their requests, which puts it back in the admin's queue.
create_checkout       - A Square payment link for one student and plan; paying it upgrades the plan (see square_webhook).
square_webhook        - Square calls this when a payment completes. A signed payment for a link from create_checkout
                        switches that student's plan, with a note on their upgrade request, so no approval is needed.
record_activity       - One heartbeat per active minute, so the admin can see how long each person spends in the app.
create_invite         - A student invites a friend's email and gets a link to share; a friend who joins earns them a deck.
list_invites          - The student's own invites and whether each friend has joined.
list_groups, save_group, delete_group - Pro and Pro Max: contact groups of emails.
assign_test           - Pro and Pro Max: assign a deck to a group, with a link and access code for each member.
list_tests, get_test_results, reset_test_link, delete_test - the owner's assigned tests and each member's result.
open_test, submit_test - No sign-in: a group member opens their test with the link and code, and gets their own result.
create_class_test, set_class_test_open - Pro and Pro Max: one link for a whole class instead of a group, optionally
                        limited to a school's email domain, and closing it to new students.
open_class_test, submit_class_test - A student signs in with Google (such as a Google Classroom account) to take a class
                        link, once per account; the owner's results show their Google name and email.
edit_question         - The owner edits one question of their deck; the edit is saved only if its answer checks out
                        (SymPy for math, Claude answering without the key for other subjects; see editing.py).
add_question          - The owner adds a question of their own to a deck; it's saved only if its answer checks out.
add_ai_questions      - The owner has Claude write a batch of extra questions for a deck, with the settings it was made with.
delete_question       - The owner deletes one question from a deck (not its last one).
delete_deck           - The owner deletes one of their decks with its questions and practice history. The plan count stays.
share_deck, list_deck_shares, unshare_deck - Pro and Pro Max: the owner shares a deck with another registered user by email,
                        sees who has it, and takes it back; someone it was shared with can remove it from their decks.
report_problem, list_reports, reply_report - A signed-in user reports a problem; the user and admin write back and forth.
admin_reply_report    - Admin only: answer a problem report, optionally marking it resolved.
admin_offer_promotion, admin_end_promotion - Admin only: offer a bigger plan for some months, or end it early.
respond_promotion     - The user accepts or declines an offer; an accepted plan lasts for its term, then the old plan is back.
admin_create_offer_code, admin_list_offer_codes, admin_set_offer_code - Admin only: offer codes for Pro or Pro Max for some
                        months, with a last day to redeem and an optional number of uses, to send with the /join link.
check_offer_code      - No sign-in: whether a code can be redeemed (or why not, such as expired), for the /join page.
redeem_offer_code     - A signed-in user redeems a code: its plan for its months from today, then their own plan is back.
admin_send_offer_code - Admin only: send a code to accounts/emails; it shows on their home page with share buttons.
dismiss_offer_send    - The person hides a code the admin sent them.
accept_terms          - The signed-in user agrees to the current Terms of Use (version and time are kept on the account).
create_challenge      - A student turns a finished practice session into a link that challenges a friend to beat their score.
open_challenge, submit_challenge - No sign-in: a friend plays the same questions, graded here, and sees both results.
claim_challenge       - A friend who signs up after playing saves their result to their new account.
list_challenges       - The challenges a student sent, with every friend's result, and the ones they played and saved.
challenge_page        - Serves /c/TOKEN with link-preview tags for Facebook and others, and /c/TOKEN/card.png, the score card.
create_public_test, list_public_tests, public_test_players, remove_public_player, delete_public_test, set_public_samples -
                        Admin only: public links to a deck's test, everyone who played each one, taking a result off
                        the leaderboard, and sample players that fill a new leaderboard until real players join.
open_public_test, submit_public_test - No sign-in: anyone plays a public link under a name, graded here.
claim_public_test     - A player who signs up after playing puts their result on that test's leaderboard. One result per
                        account and test: once claimed, the link shows that player their result instead of a new try.
public_test_page      - Serves /p/TOKEN with the leaderboard in its link preview, and /p/TOKEN/card.png, the leaderboard card.
create_question_post, list_question_posts, delete_question_post - Admin only: a social media post of one question from a
                        deck, with a card picture and a link.
open_question_post, check_post_answer - No sign-in: anyone answers the posted question, then more from the same deck.
save_post_deck        - A visitor who signs up (or is signed in) saves the post's whole deck to their account.
question_post_page    - Serves /q/TOKEN with the question in its link preview, and /q/TOKEN/card.png, the question card.
set_teacher           - The owner marks their account as a teacher's (asked right after sign-up) or not.
list_teacher_exams    - Teacher accounts and the admin: the /teacher-exams page's state-by-state math teacher certification exams and their
                        decks (teacher_exams.py). generate_deck with certExam (admin only) builds those decks.
site_stats            - No sign-in: /api/stats, how many AI decks have been built and answers checked, for the tutors page.
admin_make_reel       - Admin only, on demand: Claude writes a short, fun Instagram Reel for tutors about one everyday
                        headache MathSprint takes care of, and it's animated with music into an MP4 (reels.py, reel_video.py).
admin_list_reels      - Admin only: the latest Reels with captions.
admin_list_mocks, admin_create_mock, admin_build_mock_module, admin_get_mock, admin_delete_mock,
admin_create_mock_link, admin_update_mock_link - Admin only: SAT and PSAT mock tests (mock_exams.py) built module by
                        module by Claude (mock_exams_writer.py), and public links to them (/mock/TOKEN).
open_mock, submit_mock_module - No sign-in: anyone takes a mock test from a link, module by module with the real
                        timing and adaptive second modules, graded here, and sees their estimated score.
claim_mock            - Saves a finished (or started) mock test to the signed-in account.
my_mock_tests         - A signed-in student's mock test scores over time, strong and weak areas, and the open tests.
reel_file             - Serves /reel/TOKEN.mp4, a Reel's video, to play on the admin's home page or download (?download=1).
"""

from __future__ import annotations

import base64
import json
import logging
import secrets
import os
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

from firebase_admin import auth, firestore, initialize_app
from firebase_functions import https_fn, options
from firebase_functions.params import IntParam, StringParam

import accounts
import cards
import challenges
import choices
import copies
import credit
import engagement
import groups
import leaderboards
import mock_exams
import offers
import payments
import posts
import public_decks
import teacher_exams
import more_questions
import sharing
import subjects
from accounts import AccessDenied

initialize_app()
options.set_global_options(region="us-central1", max_instances=10)

DIFFICULTIES = {"Easy", "Medium", "Hard", "Mixed"}

log = logging.getLogger(__name__)


def _require_user(req: https_fn.CallableRequest) -> str:
    if req.auth is None:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.UNAUTHENTICATED, "Sign in to create decks.")
    return req.auth.uid


def _require_admin(req: https_fn.CallableRequest) -> str:
    uid = _require_user(req)
    if not accounts.is_admin(req.auth.token):
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.PERMISSION_DENIED, "Only the admin can manage accounts.")
    return uid


def _clean(text, limit: int) -> str:
    return str(text or "").strip()[:limit]


def _denied(message: str) -> https_fn.HttpsError:
    return https_fn.HttpsError(https_fn.FunctionsErrorCode.PERMISSION_DENIED, message)


def _account_ref(db, uid: str):
    return db.collection("accounts").document(uid)


def _load_account(db, req: https_fn.CallableRequest) -> dict:
    """Reads the caller's account, creating it with the default plan the first time they show up."""
    ref = _account_ref(db, req.auth.uid)
    snap = ref.get()
    if snap.exists:
        return snap.to_dict()
    token = req.auth.token or {}
    account = accounts.new_account(token.get("email", ""), token.get("name", ""))
    source = _signup_ref((req.data or {}).get("ref") if isinstance(req.data, dict) else None)
    if source:
        account["signupRef"] = source
    if _agreed_terms(req):  # ticked "I agree" on the sign-up form
        account.update(_terms_fields("signup"))
    ref.set({**account, "createdAt": firestore.SERVER_TIMESTAMP})
    # A brand new account: if a friend invited this email, credit them.
    _claim_invite(db, req.auth.uid, token.get("email", ""), (req.data or {}).get("invite") if isinstance(req.data, dict) else None)
    return account


def _agreed_terms(req: https_fn.CallableRequest) -> bool:
    """True when the app says the person ticked "I agree to the Terms of Use" for the current version."""
    data = req.data if isinstance(req.data, dict) else {}
    return data.get("terms") == offers.TERMS_VERSION


def _terms_fields(how: str) -> dict:
    return {"termsVersion": offers.TERMS_VERSION, "termsAcceptedAt": firestore.SERVER_TIMESTAMP, "termsAcceptedVia": how}


def _signup_ref(value) -> str:
    """The ?ref= tag a new account arrived with, such as "tutors-oct": letters, digits, - and _ only."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"[^A-Za-z0-9_-]", "", value)[:40].lower()


def _claim_invite(db, uid: str, email: str, invite_token) -> None:
    """Gives one bonus deck to whoever invited this new sign-in's email. Only sign-ins made after the invite count."""
    email = (email or "").strip().lower()
    if not email:
        return
    invites = db.collection("invites")
    found = []
    if isinstance(invite_token, str) and 0 < len(invite_token) <= 64:
        snap = invites.document(invite_token).get()
        if snap.exists:
            found.append(snap)
    found += sorted(invites.where("email", "==", email).stream(), key=lambda s: _ms(s.get("createdAt")) or 0)
    try:
        joined_ms = auth.get_user(uid).user_metadata.creation_timestamp
    except auth.UserNotFoundError:
        return
    for snap in found:
        r = snap.to_dict()
        invited_ms = _ms(r.get("createdAt")) or 0
        if r.get("email") != email or r.get("status") != "invited" or r.get("inviterUid") == uid:
            continue
        if joined_ms and joined_ms + 60_000 < invited_ms:  # this person had signed up before the invite
            continue

        @firestore.transactional
        def run(transaction, ref=snap.reference, inviter=r["inviterUid"]) -> bool:
            if _txn_data(transaction, ref).get("status") != "invited":
                return False
            transaction.update(ref, {"status": "joined", "joinedUid": uid, "joinedAt": firestore.SERVER_TIMESTAMP})
            transaction.set(_account_ref(db, inviter), {"bonusDecks": firestore.Increment(1)}, merge=True)
            return True

        if run(db.transaction()):
            return


def _txn_data(transaction, ref) -> dict:
    snap = ref.get(transaction=transaction)
    return snap.to_dict() if snap.exists else {}


def _reserve_deck(db, req: https_fn.CallableRequest, count: int, admin: bool, code_valid: bool, given_code: object) -> None:
    """Checks the plan and access code and takes one deck from the plan atomically, so two tabs can't both use the last deck
    (or the last deck that needs no code)."""

    ref = _account_ref(db, req.auth.uid)

    @firestore.transactional
    def run(transaction):
        snap = ref.get(transaction=transaction)
        if snap.exists:
            account = snap.to_dict()
            accounts.check_can_generate(account, count, admin)
            accounts.check_code(account, code_valid, given_code, admin)
            transaction.update(ref, {"decksCreated": firestore.Increment(1)})
        else:
            token = req.auth.token or {}
            account = accounts.new_account(token.get("email", ""), token.get("name", ""))
            accounts.check_can_generate(account, count, admin)
            transaction.set(ref, {**account, "decksCreated": 1, "createdAt": firestore.SERVER_TIMESTAMP})

    run(db.transaction())


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY", "DECK_ACCESS_CODE"], timeout_sec=1800, memory=options.MemoryOption.GB_1)
def generate_deck(req: https_fn.CallableRequest) -> dict:
    # Imported here, not at the top: anthropic and SymPy are slow to load, and Firebase gives a deploy
    # only 10 seconds to load this file and list its functions.
    from generator import DeckRequest, GenerationError, Progress

    uid = _require_user(req)
    admin = accounts.is_admin(req.auth.token)
    data = req.data or {}
    db = firestore.client()
    code_doc = db.collection("accessCodes").document(uid).get()
    account_code = code_doc.get("code") if code_doc.exists else None
    code_valid = accounts.code_ok(data.get("accessCode"), account_code, os.environ.get("DECK_ACCESS_CODE"), admin)
    topic = _clean(data.get("topic"), 200)
    pdf = _pdf_bytes(data.get("pdf"))
    # The admin builds the teacher certification exam decks: questions written to the exam's content categories.
    exam = data.get("certExam")
    if exam is not None:
        if not admin:
            raise _denied("Only the admin builds teacher exam decks.")
        if not teacher_exams.is_exam(exam):
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "That exam isn't on the list.")
        pdf = None
        focus = data.get("certFocus")
        topic = teacher_exams.deck_title(exam, focus)
    if not topic and pdf is None:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Tell me what to practice.")
    try:
        count = max(accounts.MIN_QUESTIONS, min(accounts.MAX_QUESTIONS, int(data.get("count", 10))))
    except (TypeError, ValueError):
        count = 10
    try:
        _reserve_deck(db, req, count, admin, code_valid, data.get("accessCode"))
    except AccessDenied as e:
        raise _denied(str(e))
    difficulty = data.get("difficulty") if data.get("difficulty") in DIFFICULTIES else "Medium"
    request = DeckRequest(
        topic=topic,
        count=count,
        difficulty=difficulty,
        level=_clean(data.get("level"), 80),
        notes=_clean(data.get("notes"), 600),
        subject=subjects.pick(data.get("subject"), _subject_list(db)),
        choices_only=bool(data.get("choicesOnly")),
    )
    if exam is not None:
        request.subject = subjects.DEFAULT
        request.level = f"{teacher_exams.exam_label(exam)} teacher certification"
        request.exam = teacher_exams.brief(exam)
        request.exam_plan = teacher_exams.plan(exam, focus, count)
    progress_ref = _progress_ref(db, uid, data.get("progressId"), count, pdf is not None)
    if progress_ref is not None:
        request.progress = Progress(count, lambda snap: progress_ref.set({**snap, "updatedAt": firestore.SERVER_TIMESTAMP}, merge=True))

    try:
        # Read only after the deck is reserved, so plan limits and access codes apply before any AI credit is spent.
        if pdf is not None:
            from generator import read_pdf

            source = read_pdf(pdf, topic, subject=request.subject)
            request.topic = topic or source.topic
            request.level = request.level or source.level
            request.source = source.summary
            if request.progress:
                request.progress.set_stage("writing")
        request.level = request.level or "High school or college"
        # An exam deck goes straight to the teacher exams page, for every teacher account, under a title naming the exam.
        cert = {
            "certExam": exam, "examPace": teacher_exams.minutes_per_question(exam), "title": topic,
            # Kept so questions added later (add_ai_questions) cover the same content category.
            **({"certFocus": focus} if isinstance(focus, int) and not isinstance(focus, bool) else {}),
        } if exam is not None else None
        result = _build_and_save(db, uid, request.topic, difficulty, request, _clean(data.get("pdfName"), 120) if pdf is not None else "", cert)
        if request.progress:
            request.progress.end(deckId=result["deckId"], dropped=result["dropped"])
        return result
    except Exception as e:
        # A deck that never got saved shouldn't count against the plan.
        _account_ref(db, uid).update({"decksCreated": firestore.Increment(-1)})
        if isinstance(e, GenerationError):
            message = f"{e} ({e.detail})" if admin and e.detail else str(e)
            code = https_fn.FunctionsErrorCode.FAILED_PRECONDITION
        else:
            # Anything else would reach the app as a bare "INTERNAL"; log the cause and say something useful instead.
            log.exception("generate_deck failed for topic %r", request.topic)
            detail = f" ({type(e).__name__}: {e})" if admin else ""
            message, code = f"The deck couldn't be built. Try again.{detail}", https_fn.FunctionsErrorCode.INTERNAL
        if request.progress:
            request.progress.end(error=message)
        raise https_fn.HttpsError(code, message)
    finally:
        _record_spend(db)


def _progress_ref(db, uid: str, progress_id, total: int, pdf: bool):
    """The document the app watches for the progress bar while a deck is built, under an id the app picked.
    None if the app didn't ask for one (an older version) or the id isn't a plain Firestore id. It ends with the new
    deck's id or the error, and the app deletes it once it has read that."""
    if not isinstance(progress_id, str) or not re.fullmatch(r"[A-Za-z0-9]{10,40}", progress_id):
        return None
    ref = db.collection("deckProgress").document(progress_id)
    try:
        ref.set({
            "ownerId": uid, "total": total, "written": 0, "checked": 0, "fixing": 0,
            "stage": "reading" if pdf else "writing", "updatedAt": firestore.SERVER_TIMESTAMP,
        })
    except Exception:
        log.warning("couldn't start deck progress", exc_info=True)
        return None
    return ref


def _pdf_bytes(value) -> bytes | None:
    """The uploaded PDF, sent base64-encoded; None when there isn't one."""
    if not value:
        return None
    if not isinstance(value, str):
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "That file couldn't be uploaded.")
    try:
        return base64.b64decode(value, validate=True)
    except ValueError:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "That file couldn't be uploaded.")


def _subject_list(db) -> list[str]:
    """The subjects decks can be made in. Until the admin first saves the list, a starter set."""
    snap = db.collection("settings").document("subjects").get()
    return subjects.listed(snap.get("names") if snap.exists else subjects.STARTERS)


def _question_docs(result, request) -> tuple[list[dict], int]:
    """The Firestore documents for the questions Claude wrote and that passed their check, numbered from 0, and how many
    were left out."""
    from figures import diagram_doc, figure_doc
    from generator import GenerationError

    docs = [{
        "order": i,
        "prompt": q.prompt,
        "math": q.math,
        "type": q.type,
        "choices": q.choices,
        "answerValues": q.answer_values,
        "answerChoice": q.answer_choice,
        "answerDisplay": q.answer_display,
        "tolerance": q.tolerance,
        "concept": q.concept,
        "difficulty": q.difficulty,
        "steps": [s.model_dump() for s in q.steps],
        "check": q.check.model_dump(),
        # Math answers were checked by SymPy; other subjects' by Claude answering again without the key.
        "verified": True,
        **({"figure": figure_doc(q.figure)} if q.figure else {}),
        **({"figure": diagram_doc(q.diagram)} if q.diagram else {}),
        **({"pair": True} if q.pair else {}),
    } for i, q in enumerate(result.deck.questions)]
    dropped = result.dropped
    if request.choices_only:
        # Claude was asked for multiple choice only; any typed-answer question that slipped through is converted.
        docs, left_out = choices.all_choice(docs)
        dropped += left_out
        for i, d in enumerate(docs):
            d["order"] = i
        if not docs:
            raise GenerationError("No multiple choice questions could be made for that. Try again.")
    return docs, dropped


def _build_and_save(db, uid: str, topic: str, difficulty: str, request, pdf_name: str = "", extra: dict | None = None) -> dict:
    from generator import generate_deck as _generate

    result = _generate(request)
    if request.progress:
        request.progress.set_stage("saving")
    docs, dropped = _question_docs(result, request)
    deck_ref = db.collection("decks").document()
    batch = db.batch()
    batch.set(deck_ref, {
        "ownerId": uid,
        "title": result.deck.title,
        "subject": request.subject,
        "topic": topic,
        "level": request.level,
        "difficulty": difficulty,
        "topics": result.deck.topics,
        "notes": request.notes,
        "questionCount": len(docs),
        "source": "ai",
        **({"sourcePdf": pdf_name or "PDF"} if request.source else {}),
        **({"choicesOnly": True} if request.choices_only else {}),
        **(extra or {}),
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    for d in docs:
        batch.set(deck_ref.collection("questions").document(), d)
    batch.commit()

    return {"deckId": deck_ref.id, "questionCount": len(docs), "dropped": dropped}


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=120)
def explain_step(req: https_fn.CallableRequest) -> dict:
    from generator import GenerationError, explain_step as _explain  # slow to load; see generate_deck

    uid = _require_user(req)
    data = req.data or {}
    db = firestore.client()
    account = _account_ref(db, uid).get()
    if account.exists and account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    deck_id, question_id = _clean(data.get("deckId"), 64), _clean(data.get("questionId"), 64)
    deck = db.collection("decks").document(deck_id).get()
    teacher = accounts.is_teacher(account.to_dict() if account.exists else None)
    if not deck.exists or not public_decks.can_open(deck.to_dict(), uid, teacher):
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "Deck not found.")
    q = deck.reference.collection("questions").document(question_id).get()
    if not q.exists:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "Question not found.")
    step = data.get("step")
    step = int(step) if isinstance(step, (int, float)) else None
    try:
        text = _explain(q.to_dict(), step, _clean(data.get("style"), 20) or "simple")
    except GenerationError as e:
        message = f"{e} ({e.detail})" if accounts.is_admin(req.auth.token) and e.detail else str(e)
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, message)
    finally:
        _record_spend(db)
    return {"explanation": text}


def _credit_ref(db):
    return db.collection("settings").document("claudeCredit")


def _record_spend(db) -> None:
    """Adds what this instance's Claude calls cost to the running total behind the admin's credit estimate."""
    spent, calls = credit.METER.take()
    if not calls:
        return
    try:
        _credit_ref(db).set({"spentUsd": firestore.Increment(spent), "calls": firestore.Increment(calls)}, merge=True)
    except Exception:
        # The estimate is a convenience; never fail a student's deck over it.
        log.exception("couldn't record $%.4f of Claude spend", spent)


def _credit_summary(db) -> dict:
    snap = _credit_ref(db).get()
    doc = snap.to_dict() if snap.exists else {}
    return credit.summary({**doc, "setAt": _ms(doc.get("setAt"))})


@https_fn.on_call()
def admin_set_credit(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    try:
        balance = credit.parse_balance((req.data or {}).get("balanceUsd"))
    except ValueError as e:
        raise _invalid(str(e))
    db = firestore.client()
    # Spending is counted again from now, against the balance just read off the console.
    _credit_ref(db).set({"balanceUsd": balance, "spentUsd": 0, "calls": 0, "setAt": firestore.SERVER_TIMESTAMP})
    return _credit_summary(db)


@https_fn.on_call()
def get_account(req: https_fn.CallableRequest) -> dict:
    _require_user(req)
    db = firestore.client()
    account = _load_account(db, req)
    token = req.auth.token or {}
    # Keep the email and name the admin sees in step with the sign-in.
    fresh = {k: v for k, v in {"email": token.get("email"), "displayName": token.get("name")}.items() if v and account.get(k) != v}
    if _agreed_terms(req) and not offers.terms_accepted(account):
        # An existing sign-in (such as Google on the sign-up form) that ticked "I agree" on the way in.
        fresh.update(_terms_fields("signup"))
        account["termsVersion"] = offers.TERMS_VERSION
    if fresh:
        _account_ref(db, req.auth.uid).set(fresh, merge=True)
    has_code = db.collection("accessCodes").document(req.auth.uid).get().exists
    admin = accounts.is_admin(token)
    requests = db.collection("upgradeRequests")
    reports = db.collection("reports")
    if admin:
        upgrade = {"waiting": _count(requests.where("status", "==", "pending"))}
        report_counts = {"open": _count(reports.where("status", "==", "open"))}
    else:
        mine = [d.to_dict() for d in requests.where("uid", "==", req.auth.uid).stream()]
        upgrade = {
            "pendingPlan": next((r["requestedPlan"] for r in mine if _awaiting_plan(r)), None),
            "unreadReplies": sum(1 for r in mine if r.get("status") == "replied" and not r.get("userRead")),
        }
        report_counts = {"unread": sum(1 for r in reports.where("uid", "==", req.auth.uid).stream() if not r.to_dict().get("userRead", True))}
    offer = next(iter(_open_offers(db, req.auth.uid)), None)
    return {
        **accounts.summary(account, admin),
        "termsAccepted": admin or offers.terms_accepted(account),
        "hasOwnCode": has_code,
        "upgrade": upgrade,
        "reports": report_counts,
        "offer": _offer_row(offer) if offer and not admin else None,
        "sharedOffers": [] if admin else _shared_offers(db, req, account),
        **({"credit": _credit_summary(db)} if admin else {}),
    }


def _awaiting_plan(r: dict) -> bool:
    """A request still waiting on a plan decision (not a follow-up message on one already approved)."""
    return r.get("status") == "pending" and not r.get("approved")


def _now_ms() -> int:
    return int(time.time() * 1000)


def _thread(r: dict) -> list[dict]:
    """The messages on a request, oldest first. Requests made before threads existed keep their note and reply."""
    if "thread" in r:
        return list(r["thread"])
    out = []
    if r.get("message"):
        out.append({"from": "student", "text": r["message"], "at": _ms(r.get("createdAt"))})
    if r.get("status") == "replied" and (r.get("reply") or r.get("approved")):
        out.append({"from": "admin", "text": r.get("reply", ""), "at": _ms(r.get("repliedAt")), "approved": bool(r.get("approved"))})
    return out


def _count(query) -> int:
    return int(query.count().get()[0][0].value)


def _ms(dt) -> int | None:
    return int(dt.timestamp() * 1000) if dt else None


@https_fn.on_call()
def admin_list_accounts(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    db = firestore.client()
    stored = {d.id: d.to_dict() for d in db.collection("accounts").stream()}
    codes = {d.id: d.to_dict().get("code") for d in db.collection("accessCodes").stream()}
    offers = {d.get("uid"): _offer_row(d) for d in db.collection("promotions").where("status", "==", "offered").stream()}
    rows = []
    now = _now_ms()
    # Firebase Auth is the full list of sign-ins, including people who never opened the app after signing up.
    for user in auth.list_users().iterate_all():
        account = stored.get(user.uid) or accounts.new_account(user.email or "", user.display_name or "")
        token = {"email": user.email or "", "email_verified": user.email_verified}
        meta = user.user_metadata
        rows.append({
            "uid": user.uid,
            "email": user.email or account.get("email", ""),
            "displayName": user.display_name or account.get("displayName", ""),
            "accessCode": codes.get(user.uid),
            "createdAt": meta.creation_timestamp if meta else None,
            "lastSignInAt": meta.last_sign_in_timestamp if meta else None,
            "invitesJoined": accounts.bonus_decks(account),
            "signupRef": account.get("signupRef") or None,
            "offer": offers.get(user.uid),
            **accounts.activity_summary(account, now),
            **accounts.summary(account, accounts.is_admin(token)),
        })
    rows.sort(key=lambda r: (not r["isAdmin"], -(r["createdAt"] or 0)))
    return {"accounts": rows, "plans": {k: vars(p) for k, p in accounts.PLANS.items()}}


def _rows(collection, fields: list[str]) -> list[dict]:
    """Every document in a collection with just the fields asked for, timestamps in milliseconds, and its id."""
    out = []
    for d in collection.select(fields).stream():
        r = {k: (_ms(v) if hasattr(v, "timestamp") else v) for k, v in (d.to_dict() or {}).items()}
        out.append({**r, "id": d.id})
    return out


def _engagement(db) -> tuple[dict[str, dict], list[dict]]:
    """Everyone's engagement rows and every quiz link with its owner, read from all the collections at once."""
    users = []
    for user in auth.list_users().iterate_all():
        meta = user.user_metadata
        users.append({
            "uid": user.uid,
            "email": user.email or "",
            "displayName": user.display_name or "",
            "createdAt": meta.creation_timestamp if meta else None,
            "lastSignInAt": meta.last_sign_in_timestamp if meta else None,
            "isAdmin": accounts.is_admin({"email": user.email or "", "email_verified": user.email_verified}),
        })
    by_id = lambda rows: {r["id"]: r for r in rows}  # noqa: E731
    return engagement.build_all(
        users,
        account_docs={d.id: d.to_dict() for d in db.collection("accounts").select(["activeSeconds", "activeDays", "lastBeatAt", "decksCreated"]).stream()},
        decks=by_id(_rows(db.collection("decks"), ["ownerId", "title", "subject", "createdAt", "sharedWith", "fromPost", "source"])),
        sessions=_rows(db.collection("sessions"), ["ownerId", "deckId", "status"]),
        challenges=by_id(_rows(db.collection("challenges"), ["challengerUid", "sessionId", "deckTitle", "createdAt"])),
        attempts=_rows(db.collection("challengeAttempts"), ["challengeId", "status", "claimedUid", "startedAtMs"]),
        tests=by_id(_rows(db.collection("tests"), ["ownerUid", "deckId", "deckTitle", "groupName", "createdAt", "classToken", "open"])),
        takers=_rows(db.collection("testTakers"), ["testId", "email", "status", "createdAt", "kind"]),
        public_tests=by_id(_rows(db.collection("publicTests"), ["ownerUid", "deckId", "deckTitle", "createdAt"])),
        public_attempts=_rows(db.collection("publicAttempts"), ["testId", "status", "claimedUid", "startedAtMs"]),
        posts=_rows(db.collection("questionPosts"), ["ownerUid", "deckId", "deckTitle", "answers", "createdAt"]),
        invites=_rows(db.collection("invites"), ["inviterUid", "status", "joinedUid"]),
        now_ms=_now_ms(),
    )


@https_fn.on_call(timeout_sec=300, memory=options.MemoryOption.GB_1)
def admin_list_links(req: https_fn.CallableRequest) -> dict:
    """Admin only: every quiz link anyone has made (challenges, class links, group tests, public tests, question posts),
    newest first, with its owner and how far it went."""
    _require_admin(req)
    _, links = _engagement(firestore.client())
    return {"links": engagement.all_links(links)}


@https_fn.on_call(timeout_sec=300, memory=options.MemoryOption.GB_1)
def admin_engagement(req: https_fn.CallableRequest) -> dict:
    """Admin only. Without a uid: everyone ranked by score. With one: that person's row with their decks."""
    _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    rows, links = _engagement(db)
    uid = _clean(data.get("uid"), 128)
    if uid:
        if uid not in rows:
            raise _not_found("That account doesn't exist.")
        return {"user": rows[uid], "scoring": engagement.scoring(), "channels": engagement.CHANNEL_LABELS}
    users_out = [{k: v for k, v in r.items() if k != "decks"} for r in engagement.ranked(rows, include_admin=True)]
    return {"users": users_out, "links": engagement.top_links(links), "scoring": engagement.scoring(), "channels": engagement.CHANNEL_LABELS}


@https_fn.on_call()
def admin_update_account(req: https_fn.CallableRequest) -> dict:
    admin_uid = _require_admin(req)
    data = req.data or {}
    uid = _clean(data.get("uid"), 128)
    if not uid:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Pick an account.")
    try:
        user = auth.get_user(uid)
    except auth.UserNotFoundError:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "That account doesn't exist.")
    try:
        changes = accounts.clean_update(data)
    except ValueError as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, str(e))
    if changes.get("status") == "suspended" and uid == admin_uid:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "You can't suspend your own account.")

    db = firestore.client()
    ref = _account_ref(db, uid)
    if not ref.get().exists:
        ref.set({**accounts.new_account(user.email or "", user.display_name or ""), "createdAt": firestore.SERVER_TIMESTAMP})
    if changes:
        ref.update({**changes, "updatedAt": firestore.SERVER_TIMESTAMP})
    if "status" in changes:
        # Disabling the sign-in stops new sessions; revoking ends the ones already open within the hour.
        suspended = changes["status"] == "suspended"
        auth.update_user(uid, disabled=suspended)
        if suspended:
            auth.revoke_refresh_tokens(uid)

    code_ref = db.collection("accessCodes").document(uid)
    if "accessCode" in data:
        code = data["accessCode"]
        if code is None or str(code).strip() == "":
            code_ref.delete()
        else:
            code = accounts.new_code() if code == "generate" else _clean(code, 64)
            if len(code) < 6:
                raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Use a code of at least 6 characters.")
            code_ref.set({"code": code, "updatedAt": firestore.SERVER_TIMESTAMP})
    return {"ok": True}


@https_fn.on_call(timeout_sec=300)
def admin_delete_account(req: https_fn.CallableRequest) -> dict:
    admin_uid = _require_admin(req)
    uid = _clean((req.data or {}).get("uid"), 128)
    if not uid:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Pick an account.")
    if uid == admin_uid:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "You can't delete your own account.")
    try:
        user = auth.get_user(uid)
        if accounts.is_admin({"email": user.email, "email_verified": user.email_verified}):
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "The admin account can't be deleted.")
    except auth.UserNotFoundError:
        user = None  # Sign-in already gone; still clean up whatever data is left.

    db = firestore.client()
    # Remove the sign-in first so the person can't keep writing while their data is deleted.
    if user is not None:
        auth.delete_user(uid)
    decks = list(db.collection("decks").where("ownerId", "==", uid).stream())
    for deck in decks:
        db.recursive_delete(deck.reference)  # the deck, its questions and share records
    for deck in db.collection("decks").where("sharedWith", "array_contains", uid).stream():
        deck.reference.collection("shares").document(uid).delete()
        deck.reference.update({"sharedWith": firestore.ArrayRemove([uid])})
    sessions = list(db.collection("sessions").where("ownerId", "==", uid).stream())
    writer = db.bulk_writer()
    for s in sessions:
        writer.delete(s.reference)
    for r in db.collection("upgradeRequests").where("uid", "==", uid).stream():
        writer.delete(r.reference)
    for r in db.collection("invites").where("inviterUid", "==", uid).stream():
        writer.delete(r.reference)
    for collection in ("reports", "promotions"):
        for r in db.collection(collection).where("uid", "==", uid).stream():
            writer.delete(r.reference)
    for collection in ("groups", "testTakers"):
        for r in db.collection(collection).where("ownerUid", "==", uid).stream():
            writer.delete(r.reference)
    for r in db.collection("testTakers").where("uid", "==", uid).stream():  # their own class link attempts
        if r.get("ownerUid") != uid:  # already deleted above
            writer.delete(r.reference)
    for t in db.collection("tests").where("ownerUid", "==", uid).stream():
        db.recursive_delete(t.reference)  # the test and its copy of the questions
    for c in db.collection("challenges").where("challengerUid", "==", uid).stream():
        db.recursive_delete(c.reference)  # the challenge and its copy of the questions
    for field in ("challengerUid", "claimedUid"):
        for r in db.collection("challengeAttempts").where(field, "==", uid).stream():
            writer.delete(r.reference)
    boards = set()
    for r in db.collection("publicAttempts").where("claimedUid", "==", uid).stream():
        boards.add(r.get("testId"))
        writer.delete(r.reference)
    for ref in (_account_ref(db, uid), db.collection("accessCodes").document(uid), db.collection("users").document(uid)):
        writer.delete(ref)
    writer.close()
    for test_id in boards:  # their names come off the leaderboards they were on
        test = db.collection("publicTests").document(test_id)
        if test.get().exists:
            _refresh_board(db, test)
    return {"ok": True, "decks": len(decks), "sessions": len(sessions)}


def _request_row(doc) -> dict:
    r = doc.to_dict()
    return {
        "id": doc.id,
        "uid": r.get("uid"),
        "email": r.get("email", ""),
        "displayName": r.get("displayName", ""),
        "currentPlan": r.get("currentPlan"),
        "requestedPlan": r.get("requestedPlan"),
        "message": r.get("message", ""),
        "status": r.get("status"),
        "reply": r.get("reply", ""),
        "thread": _thread(r),
        "updatedAt": _ms(r.get("updatedAt")) or _ms(r.get("repliedAt")) or _ms(r.get("createdAt")),
        "approved": bool(r.get("approved")),
        "paid": bool(r.get("paid")),
        "userRead": bool(r.get("userRead")),
        "createdAt": _ms(r.get("createdAt")),
        "repliedAt": _ms(r.get("repliedAt")),
    }


@https_fn.on_call()
def request_upgrade(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    data = req.data or {}
    db = firestore.client()
    account = _load_account(db, req)
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    requests = db.collection("upgradeRequests")
    has_pending = any(_awaiting_plan(d.to_dict()) for d in requests.where("uid", "==", uid).where("status", "==", "pending").stream())
    plan = data.get("plan")
    try:
        accounts.check_upgrade_request(account.get("plan", accounts.DEFAULT_PLAN), plan, has_pending, accounts.is_admin(req.auth.token))
    except AccessDenied as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, str(e))
    token = req.auth.token or {}
    ref = requests.document()
    message = _clean(data.get("message"), accounts.MAX_MESSAGE)
    ref.set({
        "uid": uid,
        "email": token.get("email") or account.get("email", ""),
        "displayName": token.get("name") or account.get("displayName", ""),
        "currentPlan": account.get("plan", accounts.DEFAULT_PLAN),
        "requestedPlan": plan,
        "message": message,
        "thread": [{"from": "student", "text": message, "at": _now_ms()}] if message else [],
        "status": "pending",
        "userRead": False,
        "createdAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return {"id": ref.id}


@https_fn.on_call()
def list_upgrade_requests(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    requests = db.collection("upgradeRequests")
    if accounts.is_admin(req.auth.token):
        docs = list(requests.order_by("createdAt", direction=firestore.Query.DESCENDING).limit(200).stream())
    else:
        docs = list(requests.where("uid", "==", uid).stream())
        # Opening the list is how a student reads the admin's replies.
        if (req.data or {}).get("markRead"):
            for d in docs:
                if d.get("status") == "replied" and not d.to_dict().get("userRead"):
                    d.reference.update({"userRead": True})
    rows = sorted((_request_row(d) for d in docs), key=lambda r: -(r["updatedAt"] or 0))
    return {"requests": rows}


@https_fn.on_call()
def admin_reply_upgrade(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    data = req.data or {}
    request_id = _clean(data.get("id"), 128)
    reply = _clean(data.get("reply"), accounts.MAX_MESSAGE)
    approve = bool(data.get("approve"))
    if not request_id:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Pick a request.")
    if not reply and not approve:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Write a reply first.")
    db = firestore.client()
    ref = db.collection("upgradeRequests").document(request_id)
    snap = ref.get()
    if not snap.exists:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "That request no longer exists.")
    r = snap.to_dict()
    approve = approve and not r.get("approved")
    if approve:
        account_ref = _account_ref(db, r["uid"])
        if not account_ref.get().exists:
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "That account no longer exists.")
        account_ref.update({"plan": r["requestedPlan"], "updatedAt": firestore.SERVER_TIMESTAMP})
    message = {"from": "admin", "text": reply, "at": _now_ms()}
    if approve:
        message["approved"] = True
    ref.update({
        "status": "replied",
        "reply": reply,
        "approved": approve or bool(r.get("approved")),
        "thread": _thread(r) + [message],
        "userRead": False,
        "repliedAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return {"ok": True}


@https_fn.on_call()
def admin_delete_upgrade(req: https_fn.CallableRequest) -> dict:
    """Deletes a whole upgrade request, or with `index` and `at` just that one message. The student loses it too.
    A plan already approved stays as it is."""
    _require_admin(req)
    data = req.data or {}
    request_id = _clean(data.get("id"), 128)
    if not request_id:
        raise _invalid("Pick a request.")
    db = firestore.client()
    ref = db.collection("upgradeRequests").document(request_id)
    if "index" not in data:
        if not ref.get().exists:
            raise _not_found("That request no longer exists.")
        ref.delete()
        return {"ok": True}

    @firestore.transactional
    def run(transaction) -> None:
        snap = ref.get(transaction=transaction)
        if not snap.exists:
            raise _not_found("That request no longer exists.")
        thread = _thread(snap.to_dict())
        i = data.get("index")
        # The time stamp guards against a message that moved because another one arrived or went.
        if not isinstance(i, int) or not 0 <= i < len(thread) or thread[i].get("at") != data.get("at"):
            raise _not_found("That message has changed. Reload the page and try again.")
        transaction.update(ref, {"thread": thread[:i] + thread[i + 1:], "updatedAt": firestore.SERVER_TIMESTAMP})

    run(db.transaction())
    return {"ok": True}


@https_fn.on_call()
def reply_upgrade(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    data = req.data or {}
    request_id = _clean(data.get("id"), 128)
    text = _clean(data.get("text"), accounts.MAX_MESSAGE)
    if not request_id:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Pick a request.")
    if not text:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, "Write a message first.")
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    ref = db.collection("upgradeRequests").document(request_id)
    snap = ref.get()
    # Someone else's request looks the same as a missing one.
    if not snap.exists or snap.to_dict().get("uid") != uid:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, "That request no longer exists.")
    r = snap.to_dict()
    ref.update({
        "status": "pending",  # back in the admin's queue
        "thread": _thread(r) + [{"from": "student", "text": text, "at": _now_ms()}],
        "userRead": True,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return {"ok": True}


# Square payments. Prices are asked for on the first deploy and kept in functions/.env.<project>, in cents.
SQUARE_PRICES = {
    "pro": IntParam("SQUARE_PRO_PRICE_CENTS", description="Price of Pro in cents, e.g. 999 for $9.99"),
    "promax": IntParam("SQUARE_PROMAX_PRICE_CENTS", description="Price of Pro Max in cents, e.g. 1999 for $19.99"),
}
SQUARE_ENVIRONMENT = StringParam("SQUARE_ENVIRONMENT", default="production", description="production, or sandbox for testing")
_square_location: dict = {}


def _price_cents(plan: object) -> int:
    try:
        return int(SQUARE_PRICES[plan].value) if plan in SQUARE_PRICES else 0
    except (TypeError, ValueError):
        return 0


def _square(method: str, path: str, body: dict | None = None) -> dict:
    """One call to the Square API with the seller's access token."""
    request = urllib.request.Request(
        payments.api_host(SQUARE_ENVIRONMENT.value) + path,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {os.environ.get('SQUARE_ACCESS_TOKEN', '')}",
            "Square-Version": payments.SQUARE_VERSION,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as r:  # noqa: S310 - Square's API
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        log.error("Square %s %s failed: %s %s", method, path, e.code, e.read().decode("utf-8", "replace")[:1000])
        raise


def _main_location() -> dict:
    """The seller's main Square location, which payments are taken at, and its currency."""
    if not _square_location:
        location = _square("GET", "/v2/locations/main")["location"]
        _square_location.update(id=location["id"], currency=location.get("currency") or "USD")
    return _square_location


@https_fn.on_call(secrets=["SQUARE_ACCESS_TOKEN"], timeout_sec=30)
def create_checkout(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    account = _load_account(db, req)
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    plan = (req.data or {}).get("plan")
    price = _price_cents(plan)
    try:
        payments.check_checkout(accounts.base_plan_id(account), plan, price, accounts.is_admin(req.auth.token))
    except AccessDenied as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, str(e))
    email = (req.auth.token or {}).get("email") or account.get("email", "")
    checkout_id = secrets.token_hex(16)
    try:
        location = _main_location()
        link = _square("POST", "/v2/online-checkout/payment-links",
                       payments.payment_link_body(checkout_id, uid, plan, email, location["id"], location["currency"], price))["payment_link"]
    except Exception:
        log.exception("Square checkout for %s failed", uid)
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.UNAVAILABLE, "Square checkout didn't open. Try again in a minute, or send us a request.")
    # Keyed by Square's order id, which every payment on this link carries back to square_webhook.
    db.collection("squareCheckouts").document(link["order_id"]).set({
        "checkoutId": checkout_id,
        "uid": uid,
        "email": email,
        "plan": plan,
        "fromPlan": accounts.base_plan_id(account),
        "amount": price,
        "currency": location["currency"],
        "linkId": link.get("id", ""),
        "status": "open",
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return {"url": link["url"]}


@https_fn.on_request(secrets=["SQUARE_WEBHOOK_SIGNATURE_KEY"], timeout_sec=60)
def square_webhook(req: https_fn.Request) -> https_fn.Response:
    """Hosting sends /square/webhook here (firebase.json). Square retries anything but a 2xx, so a payment that isn't
    ours, or isn't complete yet, still gets a 200."""
    if req.method != "POST":
        return https_fn.Response("Method not allowed", status=405)
    body = req.get_data()
    signature = req.headers.get("x-square-hmacsha256-signature", "")
    if not payments.signature_ok(body, signature, os.environ.get("SQUARE_WEBHOOK_SIGNATURE_KEY", "")):
        log.warning("Square webhook with a bad signature")
        return https_fn.Response("Bad signature", status=403)
    payment = payments.completed_payment(body)
    if payment is None:
        return https_fn.Response("Ignored")
    db = firestore.client()
    ref = db.collection("squareCheckouts").document(payment["orderId"])
    if not ref.get().exists:
        log.info("Square payment %s isn't from a MathSprint checkout", payment["id"])
        return https_fn.Response("Not a MathSprint checkout")
    _apply_payment(db, ref, payment)
    return https_fn.Response("OK")


def _apply_payment(db, ref, payment: dict) -> None:
    """Switches the plan once per checkout, however many times Square sends the payment."""

    @firestore.transactional
    def run(transaction) -> tuple[dict, str] | None:
        c = _txn_data(transaction, ref)
        if c.get("status") == "paid":
            return None
        paid = {"paymentId": payment["id"], "paidAmount": payment["amount"], "paidCurrency": payment["currency"], "paidAt": firestore.SERVER_TIMESTAMP}
        if not payments.paid_in_full(c, payment):
            log.warning("Square payment %s for %s is short: %s", payment["id"], c.get("uid"), payment)
            transaction.update(ref, {**paid, "status": "short"})
            return None
        account_ref = _account_ref(db, c["uid"])
        account = _txn_data(transaction, account_ref)
        if not account:
            log.warning("Square payment %s is for a deleted account %s", payment["id"], c.get("uid"))
            transaction.update(ref, {**paid, "status": "no-account"})
            return None
        plan = payments.plan_after_payment(accounts.base_plan_id(account), c["plan"])
        transaction.update(account_ref, {"plan": plan, "paidAt": firestore.SERVER_TIMESTAMP, "updatedAt": firestore.SERVER_TIMESTAMP})
        transaction.update(ref, {**paid, "status": "paid"})
        return {**c, "displayName": account.get("displayName", "")}, plan

    done = run(db.transaction())
    if done:
        _note_payment(db, *done, payment)


def _note_payment(db, c: dict, plan: str, payment: dict) -> None:
    """Marks the student's waiting request as upgraded, or adds an upgraded one, so the payment shows on /upgrade and
    on the admin's requests list like an approval."""
    text = payments.paid_message(plan, payment["amount"], payment["currency"])
    message = {"from": "admin", "text": text, "at": _now_ms(), "approved": True}
    fields = {
        "status": "replied",
        "approved": True,
        "paid": True,
        "paymentId": payment["id"],
        "reply": text,
        "requestedPlan": plan,
        "userRead": False,
        "repliedAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    }
    requests = db.collection("upgradeRequests")
    for d in requests.where("uid", "==", c["uid"]).where("status", "==", "pending").stream():
        r = d.to_dict()
        if _awaiting_plan(r) and accounts.PLAN_ORDER.index(r.get("requestedPlan") if r.get("requestedPlan") in accounts.PLANS else plan) <= accounts.PLAN_ORDER.index(plan):
            d.reference.update({**fields, "thread": _thread(r) + [message]})
            return
    requests.document().set({
        **fields,
        "uid": c["uid"],
        "email": c.get("email", ""),
        "displayName": c.get("displayName", ""),
        "currentPlan": c.get("fromPlan", accounts.DEFAULT_PLAN),
        "message": "",
        "thread": [message],
        "createdAt": firestore.SERVER_TIMESTAMP,
    })


@https_fn.on_call()
def record_activity(req: https_fn.CallableRequest) -> dict:
    _require_user(req)
    db = firestore.client()
    _load_account(db, req)  # creates the account on someone's first visit
    ref = _account_ref(db, req.auth.uid)

    @firestore.transactional
    def run(transaction) -> bool:
        snap = ref.get(transaction=transaction)
        account = snap.to_dict() or {}
        if account.get("status") == "suspended":
            return False
        changes = accounts.credit_activity(account, _now_ms())
        if changes:
            transaction.update(ref, changes)
        return bool(changes)

    return {"counted": run(db.transaction())}


def _invite_row(doc) -> dict:
    r = doc.to_dict()
    return {"token": doc.id, "email": r.get("email", ""), "status": r.get("status"), "createdAt": _ms(r.get("createdAt")), "joinedAt": _ms(r.get("joinedAt"))}


@https_fn.on_call()
def create_invite(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    account = _load_account(db, req)
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    token = req.auth.token or {}
    try:
        email = accounts.clean_invite_email((req.data or {}).get("email"), token.get("email", ""))
    except AccessDenied as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, str(e))
    invites = db.collection("invites")
    mine = list(invites.where("inviterUid", "==", uid).stream())
    same = next((d for d in mine if d.get("email") == email), None)
    if same:
        return _invite_row(same)  # inviting the same friend again reuses their link
    try:
        auth.get_user_by_email(email)
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.ALREADY_EXISTS, "That person already has a MathSprint account.")
    except auth.UserNotFoundError:
        pass
    if len(mine) >= accounts.MAX_INVITES:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.RESOURCE_EXHAUSTED, f"You can have up to {accounts.MAX_INVITES} invites.")
    ref = invites.document(accounts.new_invite_token())
    ref.set({
        "inviterUid": uid,
        "inviterName": token.get("name") or account.get("displayName", ""),
        "email": email,
        "status": "invited",
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _invite_row(ref.get())


@https_fn.on_call()
def list_invites(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    rows = [_invite_row(d) for d in db.collection("invites").where("inviterUid", "==", uid).stream()]
    rows.sort(key=lambda r: -(r["createdAt"] or 0))
    return {"invites": rows}


# Groups and group tests (Pro and Pro Max). A teacher keeps groups of emails, assigns a deck to a group, and each
# member gets their own link and access code. Students take the test without signing in; answers are graded here.


def _group_owner(db, req: https_fn.CallableRequest) -> tuple[str, dict]:
    """The caller's uid and account, if their plan includes groups."""
    uid = _require_user(req)
    account = _load_account(db, req)
    try:
        groups.check_can_use_groups(account, accounts.is_admin(req.auth.token))
    except AccessDenied as e:
        raise _denied(str(e))
    return uid, account


def _not_found(message: str) -> https_fn.HttpsError:
    return https_fn.HttpsError(https_fn.FunctionsErrorCode.NOT_FOUND, message)


def _invalid(message: str) -> https_fn.HttpsError:
    return https_fn.HttpsError(https_fn.FunctionsErrorCode.INVALID_ARGUMENT, message)


def _owned(db, collection: str, doc_id: object, uid: str, missing: str):
    """A document the caller owns. Someone else's looks the same as a missing one."""
    doc_id = _clean(doc_id, 128)
    snap = db.collection(collection).document(doc_id).get() if doc_id else None
    if snap is None or not snap.exists or snap.to_dict().get("ownerUid", snap.to_dict().get("ownerId")) != uid:
        raise _not_found(missing)
    return snap


def _group_row(doc) -> dict:
    r = doc.to_dict()
    return {"id": doc.id, "name": r.get("name", ""), "emails": list(r.get("emails") or []), "updatedAt": _ms(r.get("updatedAt"))}


@https_fn.on_call()
def list_groups(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    rows = [_group_row(d) for d in db.collection("groups").where("ownerUid", "==", uid).stream()]
    rows.sort(key=lambda r: r["name"].lower())
    return {"groups": rows}


@https_fn.on_call()
def save_group(req: https_fn.CallableRequest) -> dict:
    """Creates a group, or replaces an existing group's name and emails."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    data = req.data or {}
    try:
        name, emails = groups.clean_group(data.get("name"), data.get("emails"))
    except AccessDenied as e:
        raise _invalid(str(e))
    if data.get("id"):
        ref = _owned(db, "groups", data["id"], uid, "That group no longer exists.").reference
        ref.update({"name": name, "emails": emails, "updatedAt": firestore.SERVER_TIMESTAMP})
    else:
        if _count(db.collection("groups").where("ownerUid", "==", uid)) >= groups.MAX_GROUPS:
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.RESOURCE_EXHAUSTED, f"You can have up to {groups.MAX_GROUPS} groups.")
        ref = db.collection("groups").document()
        ref.set({"ownerUid": uid, "name": name, "emails": emails, "createdAt": firestore.SERVER_TIMESTAMP, "updatedAt": firestore.SERVER_TIMESTAMP})
    return _group_row(ref.get())


@https_fn.on_call()
def delete_group(req: https_fn.CallableRequest) -> dict:
    """Tests already assigned to the group keep working; their links don't depend on the group."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    _owned(db, "groups", (req.data or {}).get("id"), uid, "That group no longer exists.").reference.delete()
    return {"ok": True}


def _new_taker(db, writer, test_id: str, uid: str, email: str) -> None:
    writer.set(db.collection("testTakers").document(groups.new_test_token()), {
        "testId": test_id,
        "ownerUid": uid,
        "email": email,
        "code": groups.new_test_code(),
        "status": "assigned",
        "wrongTries": 0,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })


@https_fn.on_call(timeout_sec=120)
def assign_test(req: https_fn.CallableRequest) -> dict:
    """Assigns a deck to a group. Assigning the same deck to the same group again adds links for emails added since."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    group = _owned(db, "groups", data.get("groupId"), uid, "That group no longer exists.")
    emails = list(group.get("emails") or [])
    if not emails:
        raise _invalid("Add some emails to the group first.")
    limit = _time_limit(data)

    tests = db.collection("tests")
    existing = next((t for t in tests.where("ownerUid", "==", uid).stream()
                     if t.get("deckId") == deck.id and t.get("groupId") == group.id), None)
    writer = db.bulk_writer()
    if existing:
        have = {t.get("email") for t in db.collection("testTakers").where("testId", "==", existing.id).stream()}
        added = [e for e in emails if e not in have]
        for e in added:
            _new_taker(db, writer, existing.id, uid, e)
        writer.close()
        existing.reference.update({"groupName": group.get("name")})
        return {"id": existing.id, "added": len(added)}

    ref = tests.document()
    questions, left_out = _copy_test_questions(deck, ref, writer, bool(data.get("choicesOnly")))
    for e in emails:
        _new_taker(db, writer, ref.id, uid, e)
    writer.close()
    # Written last, so a test only shows up once its questions and links exist.
    ref.set({
        "ownerUid": uid,
        "ownerName": (req.auth.token or {}).get("name") or (req.auth.token or {}).get("email", ""),
        "deckId": deck.id,
        "deckTitle": deck.get("title"),
        "groupId": group.id,
        "groupName": group.get("name"),
        "questionCount": len(questions),
        "timeLimitSec": limit,
        **_choices_fields(data, left_out),
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return {"id": ref.id, "added": len(emails), "leftOut": left_out}


def _test_questions_from(deck, choices_only: bool) -> tuple[list[dict], int]:
    """The deck's questions for a new test, and how many were left out. A multiple choice only test turns typed-answer
    questions into four-option ones and leaves out any that can't be (see choices.py)."""
    questions = sorted((q.to_dict() for q in deck.reference.collection("questions").stream()), key=lambda q: q.get("order", 0))
    if not questions:
        raise _invalid("That deck has no questions.")
    if not choices_only:
        return questions, 0
    picked, left_out = choices.all_choice(questions)
    if not picked:
        raise _invalid("None of this deck's questions could be made multiple choice. Turn off \"Multiple choice only\" to use it.")
    return picked, left_out


def _choices_fields(data: dict, left_out: int) -> dict:
    return {"choicesOnly": True, "leftOut": left_out} if data.get("choicesOnly") else {}


def _copy_test_questions(deck, ref, writer, choices_only: bool = False) -> tuple[list[dict], int]:
    """The test keeps its own copy of the deck's questions, so editing the deck later doesn't change a test."""
    questions, left_out = _test_questions_from(deck, choices_only)
    for i, q in enumerate(questions):
        q = {k: v for k, v in q.items() if k != "check"}  # the SymPy check isn't needed to grade
        writer.set(ref.collection("questions").document(f"{i:04d}"), {**q, "order": i})
    return questions, left_out


def _time_limit(data: dict) -> int:
    try:
        return max(0, min(6 * 3600, int(data.get("timeLimitSec") or 0)))
    except (TypeError, ValueError):
        return 0


@https_fn.on_call(timeout_sec=120)
def create_class_test(req: https_fn.CallableRequest) -> dict:
    """One link for a whole class. Students sign in with Google to take it, and each Google account gets one attempt.
    An optional domain (a school's Google Workspace, such as Google Classroom accounts) keeps everyone else out."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    try:
        domain = groups.clean_domain(data.get("domain"))
    except AccessDenied as e:
        raise _invalid(str(e))
    name = _clean(data.get("name"), groups.MAX_CLASS_NAME)
    ref = db.collection("tests").document()
    writer = db.bulk_writer()
    questions, left_out = _copy_test_questions(deck, ref, writer, bool(data.get("choicesOnly")))
    writer.close()
    ref.set({
        "ownerUid": uid,
        "ownerName": (req.auth.token or {}).get("name") or (req.auth.token or {}).get("email", ""),
        "deckId": deck.id,
        "deckTitle": deck.get("title"),
        "kind": "class",
        "classToken": groups.new_test_token(),
        "allowedDomain": domain,
        "groupId": None,
        "groupName": name,
        "questionCount": len(questions),
        "timeLimitSec": _time_limit(data),
        "open": True,
        **_choices_fields(data, left_out),
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return {"id": ref.id, "leftOut": left_out}


@https_fn.on_call()
def set_class_test_open(req: https_fn.CallableRequest) -> dict:
    """Closes a class link to new students, or opens it again. Students who already started can still finish."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    data = req.data or {}
    test = _owned(db, "tests", data.get("id"), uid, "That test no longer exists.")
    if test.to_dict().get("kind") != "class":
        raise _invalid("Only a class link can be closed.")
    test.reference.update({"open": bool(data.get("open"))})
    return _test_row(db, test.reference.get())


def _test_row(db, doc) -> dict:
    r = doc.to_dict()
    takers = db.collection("testTakers").where("testId", "==", doc.id)
    return {
        "id": doc.id,
        "deckId": r.get("deckId"),
        "deckTitle": r.get("deckTitle", ""),
        "groupId": r.get("groupId"),
        "groupName": r.get("groupName", ""),
        "kind": r.get("kind", "group"),
        "classToken": r.get("classToken"),
        "allowedDomain": r.get("allowedDomain", ""),
        "open": r.get("open", True),
        "questionCount": r.get("questionCount", 0),
        "timeLimitSec": r.get("timeLimitSec", 0),
        "choicesOnly": bool(r.get("choicesOnly")),
        "leftOut": r.get("leftOut", 0),
        "createdAt": _ms(r.get("createdAt")),
        "assigned": _count(takers),
        "completed": _count(takers.where("status", "==", "completed")),
    }


@https_fn.on_call()
def list_tests(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    deck_id = (req.data or {}).get("deckId")
    docs = [d for d in db.collection("tests").where("ownerUid", "==", uid).stream() if not deck_id or d.get("deckId") == deck_id]
    rows = sorted((_test_row(db, d) for d in docs), key=lambda r: -(r["createdAt"] or 0))
    return {"tests": rows}


def _test_questions(test_ref) -> list[dict]:
    return sorted((q.to_dict() for q in test_ref.collection("questions").stream()), key=lambda q: q.get("order", 0))


def _taker_row(doc) -> dict:
    r = doc.to_dict()
    return {
        "token": doc.id,
        "email": r.get("email", ""),
        "name": r.get("name", ""),
        "code": r.get("code", ""),
        "status": r.get("status", "assigned"),
        "score": r.get("score"),
        "usedSec": r.get("usedSec"),
        "late": bool(r.get("late")),
        "locked": int(r.get("wrongTries", 0)) >= groups.MAX_LOCKOUT_TRIES,
        "startedAt": r.get("startedAtMs"),
        "completedAt": _ms(r.get("completedAt")),
        "answers": r.get("answers") or {},
        "results": r.get("results") or {},
        # Per-question detail; tests finished before this was recorded have none.
        "times": r.get("times"),
        "visits": r.get("visits"),
        "changes": r.get("changes"),
    }


@https_fn.on_call()
def get_test_results(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    test = _owned(db, "tests", (req.data or {}).get("id"), uid, "That test no longer exists.")
    questions = _test_questions(test.reference)
    takers = [_taker_row(d) for d in db.collection("testTakers").where("testId", "==", test.id).stream()]
    takers.sort(key=lambda t: t["email"])
    return {
        "test": _test_row(db, test),
        "questions": [{k: q.get(k) for k in ("prompt", "math", "type", "answerDisplay", "concept", "figure")} for q in questions],
        "takers": takers,
        "overall": groups.overall(takers, len(questions)),
    }


@https_fn.on_call()
def reset_test_link(req: https_fn.CallableRequest) -> dict:
    """Gives one member a new access code and clears their wrong tries, for a code that leaked or got locked."""
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    taker = _owned(db, "testTakers", (req.data or {}).get("token"), uid, "That link no longer exists.")
    taker.reference.update({"code": groups.new_test_code(), "wrongTries": 0})
    return _taker_row(taker.reference.get())


@https_fn.on_call(timeout_sec=120)
def delete_test(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    uid, _ = _group_owner(db, req)
    test = _owned(db, "tests", (req.data or {}).get("id"), uid, "That test no longer exists.")
    writer = db.bulk_writer()
    for t in db.collection("testTakers").where("testId", "==", test.id).stream():
        writer.delete(t.reference)
    writer.close()
    db.recursive_delete(test.reference)
    return {"ok": True}


# The student's side. No sign-in: the link's token and the access code are the key.


def _taker(db, token: object):
    token = _clean(token, 64)
    snap = db.collection("testTakers").document(token).get() if token else None
    if snap is None or not snap.exists:
        raise _not_found("This test link doesn't work. Ask the person who sent it for a new one.")
    test = db.collection("tests").document(snap.get("testId")).get()
    if not test.exists:
        raise _not_found("This test has been removed.")
    return snap, test


def _check_test_code(snap, given) -> None:
    r = snap.to_dict()
    if int(r.get("wrongTries", 0)) >= groups.MAX_LOCKOUT_TRIES:
        raise _denied("Too many wrong codes. Ask the person who sent the link for a new code.")
    if not groups.code_matches(given, r.get("code", "")):
        snap.reference.update({"wrongTries": firestore.Increment(1)})
        raise _denied("That access code isn't right.")


def _test_meta(test, taker: dict) -> dict:
    t = test.to_dict()
    return {
        "title": t.get("deckTitle", ""),
        "from": t.get("ownerName", ""),
        "groupName": t.get("groupName", ""),
        "email": taker.get("email", ""),
        "questionCount": t.get("questionCount", 0),
        "timeLimitSec": t.get("timeLimitSec", 0),
        "status": taker.get("status", "assigned"),
    }


def _own_result(questions: list[dict], taker: dict) -> dict:
    """Only this student's own answers and score."""
    answers, results = taker.get("answers") or {}, taker.get("results") or {}
    times = taker.get("times") or []
    return {
        "score": taker.get("score", 0),
        "total": len(questions),
        "usedSec": taker.get("usedSec", 0),
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "answer": answers.get(str(i), ""),
            "correct": bool(results.get(str(i))),
            "answerDisplay": q.get("answerDisplay", ""),
            "steps": q.get("steps") or [],
            "sec": times[i] if i < len(times) else None,
        } for i, q in enumerate(questions)],
    }


@https_fn.on_call()
def open_test(req: https_fn.CallableRequest) -> dict:
    """Without a code: what the test is. With the right code: starts the clock and returns the questions (no answers),
    or the student's result if they already finished."""
    db = firestore.client()
    data = req.data or {}
    snap, test = _taker(db, data.get("token"))
    taker = snap.to_dict()
    if "code" not in data:
        return _test_meta(test, taker)
    _check_test_code(snap, data.get("code"))
    questions = _test_questions(test.reference)
    now = _now_ms()
    if taker.get("status") == "assigned":
        snap.reference.update({"status": "started", "startedAtMs": now, "wrongTries": 0})
        taker = {**taker, "status": "started", "startedAtMs": now}
    meta = _test_meta(test, taker)
    if taker.get("status") == "completed":
        return {**meta, "result": _own_result(questions, taker)}
    return {**meta, **_test_in_progress(questions, taker, int(meta["timeLimitSec"] or 0), now)}


def _test_in_progress(questions: list[dict], taker: dict, limit: int, now: int) -> dict:
    """The questions without their answers, and how much time is left."""
    elapsed = (now - int(taker.get("startedAtMs") or now)) / 1000
    return {
        "elapsedSec": elapsed,
        "remainingSec": max(0, limit - elapsed) if limit else None,
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "type": q.get("type", "numeric"),
            "choices": q.get("choices") or [],
            "answerCount": len(q.get("answerValues") or []) or 1,
            "pair": bool(q.get("pair")),
        } for q in questions],
    }


@https_fn.on_call()
def submit_test(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    data = req.data or {}
    snap, test = _taker(db, data.get("token"))
    _check_test_code(snap, data.get("code"))
    questions = _test_questions(test.reference)
    taker = _grade_taker(db, test, questions, snap.reference, data)
    return {**_test_meta(test, taker), "result": _own_result(questions, taker)}


# A class link's student side. They sign in with Google; their uid picks their one attempt.


def _class_test(db, token: object):
    token = _clean(token, 64)
    found = next(iter(db.collection("tests").where("classToken", "==", token).limit(1).stream()), None) if token else None
    if found is None:
        raise _not_found("This class link doesn't work. Ask your teacher for a new one.")
    return found


def _class_student(req: https_fn.CallableRequest, test) -> dict:
    """The student's Google name and email. Anything but a Google sign-in from the allowed domain is turned away."""
    if req.auth is None:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.UNAUTHENTICATED, "Sign in with Google to take this test.")
    who = groups.google_identity(req.auth.token)
    if who is None:
        raise _denied("This test needs a Google sign-in. Sign out, then continue with Google.")
    domain = test.to_dict().get("allowedDomain") or ""
    if not groups.email_in_domain(who["email"], domain):
        raise _denied(f"This test is only for @{domain} accounts. You're signed in as {who['email']}.")
    return who


def _class_meta(test, taker: dict, who: dict) -> dict:
    return {**_test_meta(test, taker), "email": who["email"], "name": who["name"], "domain": test.to_dict().get("allowedDomain") or "",
            "open": bool(test.to_dict().get("open", True))}


@https_fn.on_call()
def open_class_test(req: https_fn.CallableRequest) -> dict:
    """Signed out: only the test's title and who it's from, so the page can ask for a Google sign-in. Signed in with
    Google: their status. With start: starts their clock (once) and returns the questions, or their result if they finished."""
    db = firestore.client()
    data = req.data or {}
    test = _class_test(db, data.get("token"))
    t = test.to_dict()
    outline = {"title": t.get("deckTitle", ""), "from": t.get("ownerName", ""), "groupName": t.get("groupName", ""),
               "questionCount": t.get("questionCount", 0), "timeLimitSec": t.get("timeLimitSec", 0),
               "domain": t.get("allowedDomain") or "", "open": bool(t.get("open", True)), "status": "assigned", "signedIn": False}
    if req.auth is None:
        return outline
    try:
        who = _class_student(req, test)
    except https_fn.HttpsError as e:
        if data.get("start"):
            raise
        # Signed in, but not with a Google account this test takes: say why, so the page can offer to switch.
        return {**outline, "signedIn": True, "problem": e.message}
    ref = db.collection("testTakers").document(groups.class_taker_id(test.id, req.auth.uid))
    snap = ref.get()
    taker = snap.to_dict() if snap.exists else {}
    if not data.get("start"):
        return {**_class_meta(test, taker, who), "signedIn": True}

    now = _now_ms()

    @firestore.transactional
    def begin(transaction) -> dict:
        current = _txn_data(transaction, ref)
        if current:
            return current
        if not test.to_dict().get("open", True):
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, "Your teacher has closed this test to new students.")
        fresh = {
            "testId": test.id,
            "ownerUid": test.get("ownerUid"),
            "kind": "class",
            "uid": req.auth.uid,
            "email": who["email"],
            "name": who["name"],
            "code": "",
            "status": "started",
            "startedAtMs": now,
            "wrongTries": 0,
            "createdAt": firestore.SERVER_TIMESTAMP,
        }
        transaction.set(ref, fresh)
        return fresh

    if not taker and _count(db.collection("testTakers").where("testId", "==", test.id)) >= groups.MAX_CLASS_TAKERS:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.RESOURCE_EXHAUSTED, "This class link is full. Ask your teacher.")
    taker = begin(db.transaction())
    questions = _test_questions(test.reference)
    meta = {**_class_meta(test, taker, who), "signedIn": True}
    if taker.get("status") == "completed":
        return {**meta, "result": _own_result(questions, taker)}
    return {**meta, **_test_in_progress(questions, taker, int(meta["timeLimitSec"] or 0), now)}


@https_fn.on_call()
def submit_class_test(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    data = req.data or {}
    test = _class_test(db, data.get("token"))
    who = _class_student(req, test)
    ref = db.collection("testTakers").document(groups.class_taker_id(test.id, req.auth.uid))
    questions = _test_questions(test.reference)
    taker = _grade_taker(db, test, questions, ref, data)
    return {**_class_meta(test, taker, who), "signedIn": True, "result": _own_result(questions, taker)}


def _grade_taker(db, test, questions: list[dict], ref, data: dict) -> dict:
    """Grades one student's answers, once. A second tab or a retry gets the first submission back."""

    @firestore.transactional
    def run(transaction) -> dict:
        taker = _txn_data(transaction, ref)
        if taker.get("status") == "completed":
            return taker  # a second tab or a retry: keep the first submission
        if taker.get("status") != "started":
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, "Open the test before sending answers.")
        now = _now_ms()
        limit = int(test.get("timeLimitSec") or 0)
        used = (now - int(taker.get("startedAtMs") or now)) / 1000
        answers = groups.clean_answers(data.get("answers"), len(questions))
        graded = groups.grade(questions, answers)
        changes = {
            "status": "completed",
            "answers": answers,
            "results": graded["results"],
            "score": graded["score"],
            "usedSec": round(min(used, limit) if limit else used),
            "late": bool(limit) and used * 1000 > limit * 1000 + groups.LATE_GRACE_MS,
            "completedAt": firestore.SERVER_TIMESTAMP,
        }
        if isinstance(data.get("times"), list):  # a page loaded before timing was added sends none
            changes["times"] = groups.clean_times(data.get("times"), len(questions), used)
            changes["visits"] = groups.clean_counts(data.get("visits"), len(questions))
            changes["changes"] = groups.clean_counts(data.get("changes"), len(questions))
        transaction.update(ref, changes)
        return {**taker, **changes}

    return run(db.transaction())


# Head-to-head challenges. The challenger is signed in; the friend who plays doesn't need to be.


def _challenge_row(doc) -> dict:
    r = doc.to_dict()
    return {
        "token": doc.id,
        "sessionId": r.get("sessionId"),
        "deckTitle": r.get("deckTitle", ""),
        "from": r.get("challengerName", ""),
        "score": r.get("score", 0),
        "total": r.get("total", 0),
        "usedSec": r.get("usedSec", 0),
        "timeLimitSec": r.get("timeLimitSec", 0),
        "brag": challenges.brag(r.get("challengerName", ""), r.get("score", 0), r.get("total", 0), r.get("usedSec", 0), r.get("deckTitle", "")),
        "createdAt": _ms(r.get("createdAt")),
    }


@https_fn.on_call(timeout_sec=60)
def create_challenge(req: https_fn.CallableRequest) -> dict:
    """Makes a challenge link from one of the caller's finished sessions, or returns the one already made for it.
    The session's answers are graded again here, since the browser wrote the session's score."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    session = _owned_by(db, "sessions", (req.data or {}).get("sessionId"), uid, "ownerId", "That practice session no longer exists.")
    s = session.to_dict()
    if s.get("status") != "completed":
        raise _invalid("Finish the session first.")
    existing = next(iter(db.collection("challenges").where("sessionId", "==", session.id).limit(1).stream()), None)
    if existing is not None:
        return _challenge_row(existing)

    deck = db.collection("decks").document(str(s.get("deckId") or "")).get()
    if not deck.exists:
        raise _not_found("That deck no longer exists.")
    by_id = {q.id: q.to_dict() for q in deck.reference.collection("questions").stream()}
    # Questions deleted from the deck since are left out, and each answer stays with its own question.
    kept = [(k, by_id[i]) for k, i in enumerate(s.get("questionIds") or []) if i in by_id]
    questions = [q for _, q in kept]
    if not questions:
        raise _invalid("That session has no questions.")
    answers = s.get("answers") if isinstance(s.get("answers"), dict) else {}
    answers = {str(n): answers.get(str(k), answers.get(k)) for n, (k, _) in enumerate(kept)}
    graded = groups.grade(questions, groups.clean_answers(answers, len(questions)))
    limit = max(0, int(s.get("timeLimitSec") or 0))
    who = req.auth.token or {}
    name = challenges.clean_name((who.get("name") or "").split(" ")[0] or (who.get("email") or "").split("@")[0])

    ref = db.collection("challenges").document(challenges.new_token())
    writer = db.bulk_writer()
    for i, q in enumerate(questions):
        q = {k: v for k, v in q.items() if k != "check"}
        writer.set(ref.collection("questions").document(f"{i:04d}"), {**q, "order": i})
    writer.close()
    ref.set({  # written last, so a link only works once its questions exist
        "challengerUid": uid,
        "challengerName": name,
        "sessionId": session.id,
        "deckTitle": s.get("deckTitle") or deck.get("title") or "",
        "subject": subjects.of(deck.to_dict()),
        "total": len(questions),
        "score": graded["score"],
        "results": graded["results"],
        "usedSec": challenges.challenger_time(s.get("usedSec"), limit),
        "timeLimitSec": limit,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _challenge_row(ref.get())


def _owned_by(db, collection: str, doc_id: object, uid: str, field: str, missing: str):
    doc_id = _clean(doc_id, 128)
    snap = db.collection(collection).document(doc_id).get() if doc_id else None
    if snap is None or not snap.exists or snap.get(field) != uid:
        raise _not_found(missing)
    return snap


def _challenge(db, token: object):
    token = _clean(token, 64)
    snap = db.collection("challenges").document(token).get() if token else None
    if snap is None or not snap.exists:
        raise _not_found("This challenge link doesn't work. Ask your friend for a new one.")
    return snap


def _attempt(db, challenge, attempt_token: object):
    attempt_token = _clean(attempt_token, 64)
    snap = db.collection("challengeAttempts").document(attempt_token).get() if attempt_token else None
    if snap is None or not snap.exists or snap.get("challengeId") != challenge.id:
        return None
    return snap


def _face_off(challenge, questions: list[dict], attempt: dict) -> dict:
    """Both results side by side, with the friend's own answers and the worked solutions."""
    c = challenge.to_dict()
    mine, theirs = attempt.get("results") or {}, c.get("results") or {}
    answers, times = attempt.get("answers") or {}, attempt.get("times") or []
    return {
        "outcome": challenges.outcome(attempt, c),
        "name": attempt.get("name", ""),
        "score": attempt.get("score", 0),
        "usedSec": attempt.get("usedSec", 0),
        "claimed": bool(attempt.get("claimedUid")),
        "share": attempt.get("shareId"),  # a public id for this result's card; the attempt token stays private
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "answer": answers.get(str(i), ""),
            "correct": bool(mine.get(str(i))),
            "theirsCorrect": bool(theirs.get(str(i))),
            "answerDisplay": q.get("answerDisplay", ""),
            "steps": q.get("steps") or [],
            "sec": times[i] if i < len(times) else None,
        } for i, q in enumerate(questions)],
    }


def _challenge_meta(challenge) -> dict:
    c = challenge.to_dict()
    return {
        "title": c.get("deckTitle", ""),
        "subject": subjects.of(c),
        "from": c.get("challengerName", ""),
        "score": c.get("score", 0),
        "total": c.get("total", 0),
        "usedSec": c.get("usedSec", 0),
        "timeLimitSec": c.get("timeLimitSec", 0),
    }


@https_fn.on_call()
def open_challenge(req: https_fn.CallableRequest) -> dict:
    """With just the link: who sent it and the score to beat. With start: begins a new attempt under the friend's name.
    With an attempt token: carries on that attempt, or shows its result if it's finished."""
    db = firestore.client()
    data = req.data or {}
    challenge = _challenge(db, data.get("token"))
    meta = _challenge_meta(challenge)
    attempt = _attempt(db, challenge, data.get("attempt"))
    if attempt is None and not data.get("start"):
        return meta
    questions = _test_questions(challenge.reference)
    now = _now_ms()
    if attempt is None:
        attempts = db.collection("challengeAttempts").where("challengeId", "==", challenge.id)
        if _count(attempts) >= challenges.MAX_ATTEMPTS:
            raise _denied("This challenge has been played as many times as it can. Ask your friend for a new one.")
        ref = db.collection("challengeAttempts").document(challenges.new_token())
        a = {
            "challengeId": challenge.id,
            "challengerUid": challenge.get("challengerUid"),
            "name": challenges.clean_name(data.get("name")),
            "status": "started",
            "startedAtMs": now,
            "createdAt": firestore.SERVER_TIMESTAMP,
        }
        ref.set(a)
        attempt_id = ref.id
    else:
        a, attempt_id = attempt.to_dict(), attempt.id
    if a.get("status") == "completed":
        return {**meta, "attempt": attempt_id, "result": _face_off(challenge, questions, a)}
    limit = int(meta["timeLimitSec"] or 0)
    elapsed = (now - int(a.get("startedAtMs") or now)) / 1000
    return {
        **meta,
        "attempt": attempt_id,
        "name": a.get("name", ""),
        "elapsedSec": elapsed,
        "remainingSec": max(0, limit - elapsed) if limit else None,
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "type": q.get("type", "numeric"),
            "choices": q.get("choices") or [],
            "answerCount": len(q.get("answerValues") or []) or 1,
            "pair": bool(q.get("pair")),
        } for q in questions],
    }


@https_fn.on_call()
def submit_challenge(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    data = req.data or {}
    challenge = _challenge(db, data.get("token"))
    attempt = _attempt(db, challenge, data.get("attempt"))
    if attempt is None:
        raise _not_found("This attempt no longer exists. Open the challenge link again.")
    questions = _test_questions(challenge.reference)
    ref = attempt.reference

    @firestore.transactional
    def run(transaction) -> dict:
        a = _txn_data(transaction, ref)
        if a.get("status") == "completed":
            return a  # a second tab or a retry: keep the first answers
        now = _now_ms()
        limit = int(challenge.get("timeLimitSec") or 0)
        used = (now - int(a.get("startedAtMs") or now)) / 1000
        answers = groups.clean_answers(data.get("answers"), len(questions))
        graded = groups.grade(questions, answers)
        changes = {
            "status": "completed",
            "answers": answers,
            "results": graded["results"],
            "score": graded["score"],
            "usedSec": round(min(used, limit) if limit else used),
            "times": groups.clean_times(data.get("times"), len(questions), used),
            "shareId": challenges.new_token(),
            "completedAt": firestore.SERVER_TIMESTAMP,
        }
        changes["outcome"] = challenges.outcome(changes, challenge.to_dict())
        transaction.update(ref, changes)
        return {**a, **changes}

    a = run(db.transaction())
    return {**_challenge_meta(challenge), "attempt": attempt.id, "result": _face_off(challenge, questions, a)}


@https_fn.on_call()
def claim_challenge(req: https_fn.CallableRequest) -> dict:
    """Saves a finished attempt to the signed-in account. An attempt is saved to one account only, and never to the
    challenger's own."""
    uid = _require_user(req)
    db = firestore.client()
    data = req.data or {}
    challenge = _challenge(db, data.get("token"))
    attempt = _attempt(db, challenge, data.get("attempt"))
    if attempt is None or attempt.get("status") != "completed":
        raise _not_found("That result no longer exists.")
    if challenge.get("challengerUid") == uid:
        return {"saved": False}
    ref = attempt.reference

    @firestore.transactional
    def run(transaction) -> bool:
        a = _txn_data(transaction, ref)
        if a.get("claimedUid"):
            return a.get("claimedUid") == uid
        transaction.update(ref, {"claimedUid": uid, "claimedAt": firestore.SERVER_TIMESTAMP})
        return True

    return {"saved": run(db.transaction()), "outcome": attempt.get("outcome")}


@https_fn.on_call()
def list_challenges(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    sent = []
    for c in db.collection("challenges").where("challengerUid", "==", uid).stream():
        row = _challenge_row(c)
        row["friends"] = sorted(({
            "name": a.get("name", ""),
            "status": a.get("status", "started"),
            "score": a.get("score"),
            "usedSec": a.get("usedSec"),
            "outcome": a.get("outcome"),
        } for a in (d.to_dict() for d in db.collection("challengeAttempts").where("challengeId", "==", c.id).stream())),
            key=lambda f: (f["status"] != "completed", -(f["score"] or 0), f["usedSec"] or 0))
        sent.append(row)
    sent.sort(key=lambda r: -(r["createdAt"] or 0))
    played = []
    for a in db.collection("challengeAttempts").where("claimedUid", "==", uid).stream():
        c = db.collection("challenges").document(a.get("challengeId")).get()
        if not c.exists:
            continue
        played.append({
            "token": c.id,
            "attempt": a.id,
            "deckTitle": c.get("deckTitle"),
            "from": c.get("challengerName"),
            "theirScore": c.get("score"),
            "theirSec": c.get("usedSec"),
            "score": a.get("score"),
            "usedSec": a.get("usedSec"),
            "total": c.get("total"),
            "outcome": a.get("outcome"),
            "playedAt": _ms(a.get("completedAt")),
        })
    played.sort(key=lambda r: -(r["playedAt"] or 0))
    return {"sent": sent, "played": played}


# Sharing. Hosting sends /c/** here (firebase.json), so a shared link shows the score card in its preview.
_SITE = f"{os.environ.get('GCLOUD_PROJECT') or 'mathsprint-2b113'}.web.app"
_index_cache: dict = {"html": "", "at": 0.0}


def _index_html() -> str:
    """The app's built shell, from Hosting (its asset names change on every deploy), kept for five minutes.

    app.html is the bare shell; index.html is the home page, with its own canonical link and content, so it's only a
    fallback for a Hosting deploy that predates app.html."""
    if _index_cache["html"] and time.time() - _index_cache["at"] < 300:
        return _index_cache["html"]
    try:
        with urllib.request.urlopen(f"https://{_SITE}/app.html", timeout=5) as r:  # noqa: S310 - our own site
            page = r.read().decode("utf-8")
    except urllib.error.URLError:
        with urllib.request.urlopen(f"https://{_SITE}/index.html", timeout=5) as r:  # noqa: S310 - our own site
            page = r.read().decode("utf-8")
    _index_cache.update(html=page, at=time.time())
    return page


def _shared_attempt(db, challenge, share_id: str) -> dict | None:
    share_id = _clean(share_id, 64)
    if not share_id:
        return None
    for a in db.collection("challengeAttempts").where("shareId", "==", share_id).limit(1).stream():
        if a.get("challengeId") == challenge.id:
            return a.to_dict()
    return None


@https_fn.on_request(memory=options.MemoryOption.MB_512, timeout_sec=30)
def challenge_page(req: https_fn.Request) -> https_fn.Response:
    """/c/TOKEN: the app, with this challenge's preview tags. /c/TOKEN/card.png?r=SHARE&size=story: the score card,
    for the challenge or for one friend's shared result. ?r=SHARE on the page itself previews that result."""
    parts = [p for p in req.path.split("/") if p]
    rest = parts[parts.index("c") + 1:] if "c" in parts else []  # the emulator's URL has the function's name first
    token = rest[0] if rest else ""
    want_card = rest[1:] == ["card.png"]
    db = firestore.client()
    snap = db.collection("challenges").document(_clean(token, 64)).get() if token else None
    if snap is None or not snap.exists:
        if want_card:
            return https_fn.Response("Not found", status=404)
        snap = None
    c = snap.to_dict() if snap else None
    a = _shared_attempt(db, snap, req.args.get("r", "")) if snap else None
    host = challenges.public_host(req.headers.get("X-Forwarded-Host"), _SITE)

    if want_card:
        size = "story" if req.args.get("size") == "story" else "feed"
        png = cards.render(c, a, size, host)
        return https_fn.Response(png, mimetype="image/png", headers={"Cache-Control": "public, max-age=600, s-maxage=600"})

    try:
        page = _index_html()
    except Exception:  # Hosting unreachable: send the visitor to the same page without the preview
        return https_fn.Response(status=302, headers={"Location": f"/play/{token}"})
    if c is not None:
        share = f"?r={req.args.get('r')}" if a is not None else ""
        page = challenges.with_preview(
            page,
            cards.headline(c, a),
            challenges.preview_description(c, a),
            f"https://{host}/c/{token}{share}",
            f"https://{host}/c/{token}/card.png{share}",
        )
    return https_fn.Response(page, mimetype="text/html", headers={"Cache-Control": "public, max-age=0, s-maxage=300"})


# Public test links with a leaderboard. The admin makes them; anyone plays with a name and no account; a result goes on
# the leaderboard once its player signs up and claims it. Hosting sends /p/** to public_test_page (firebase.json).


def _public_test(db, token: object):
    token = _clean(token, 64)
    snap = db.collection("publicTests").document(token).get() if token else None
    if snap is None or not snap.exists:
        raise _not_found("This test link doesn't work anymore.")
    return snap


def _public_attempt(db, test, attempt_token: object):
    attempt_token = _clean(attempt_token, 64)
    snap = db.collection("publicAttempts").document(attempt_token).get() if attempt_token else None
    if snap is None or not snap.exists or snap.get("testId") != test.id:
        return None
    return snap


def _claimed_by(db, test, uid: str | None):
    """The result this account has claimed on this test, if any. A claimed player gets one try: the link shows them
    that result from then on, so they can't come back and play again with the answers they got wrong fixed."""
    if not uid:
        return None
    snaps = list(db.collection("publicAttempts").where("testId", "==", test.id).where("claimedUid", "==", uid).stream())
    best = leaderboards.kept_result([{**s.to_dict(), "at": s.get("completedAtMs"), "_snap": s} for s in snaps])
    return best["_snap"] if best else None


def _refresh_board(db, test_ref) -> list[dict]:
    """Rebuilds the leaderboard kept on the test from every claimed result. Runs on each claim, which is rare, so a
    visitor's page and the share card read one document."""
    claimed = db.collection("publicAttempts").where("testId", "==", test_ref.id).where("ranked", "==", True).stream()
    rows = leaderboards.board([{
        "uid": a.get("claimedUid"),
        "name": a.get("name"),
        "score": a.get("score"),
        "usedSec": a.get("usedSec"),
        "at": a.get("completedAtMs"),
    } for a in (d.to_dict() for d in claimed)], test_ref.get().get("samples") or [])
    test_ref.update({"board": rows})
    return rows


def _public_meta(test) -> dict:
    t = test.to_dict()
    return {
        "title": t.get("deckTitle", ""),
        "subject": subjects.of(t),
        "total": t.get("total", 0),
        "timeLimitSec": t.get("timeLimitSec", 0),
        # Sample players look like everyone else here; only the admin sees which they are.
        "board": [{k: r[k] for k in ("name", "score", "usedSec")} for r in (t.get("board") or [])[: leaderboards.SHOWN]],
        "ranked": len(t.get("board") or []),
    }


def _public_result(test, questions: list[dict], a: dict) -> dict:
    """The player's own score and answers. Unlike a challenge, the correct answers and solutions stay hidden, so they
    can't be passed around to climb the leaderboard."""
    board = test.get("board") or []
    rank = leaderboards.rank_of(board, int(a.get("score") or 0), int(a.get("usedSec") or 0), int(a.get("completedAtMs") or 0))
    answers, results, times = a.get("answers") or {}, a.get("results") or {}, a.get("times") or []
    return {
        "name": a.get("name", ""),
        "score": a.get("score", 0),
        "usedSec": a.get("usedSec", 0),
        "claimed": bool(a.get("claimedUid")),
        "rank": rank,
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "answer": answers.get(str(i), ""),
            "correct": bool(results.get(str(i))),
            "sec": times[i] if i < len(times) else None,
        } for i, q in enumerate(questions)],
    }


def _public_row(db, doc) -> dict:
    t = doc.to_dict()
    attempts = db.collection("publicAttempts").where("testId", "==", doc.id)
    return {
        "token": doc.id,
        "deckId": t.get("deckId"),
        "deckTitle": t.get("deckTitle", ""),
        "total": t.get("total", 0),
        "timeLimitSec": t.get("timeLimitSec", 0),
        "choicesOnly": bool(t.get("choicesOnly")),
        "leftOut": t.get("leftOut", 0),
        "createdAt": _ms(t.get("createdAt")),
        "plays": _count(attempts),
        "finished": _count(attempts.where("status", "==", "completed")),
        "board": (t.get("board") or [])[:3],
        "ranked": len(t.get("board") or []),
        "samples": len(t.get("samples") or []),
        "sampleList": [{k: p[k] for k in ("name", "score", "usedSec")} for p in t.get("samples") or []],
        "samplesShowing": sum(1 for r in t.get("board") or [] if r.get("sample")),
        "shareText": leaderboards.share_text(t),
    }


def _samples_from(data: dict, total: int, limit: int) -> list[dict]:
    """The sample players a request asks for: the admin's own list, made-up ones (fill), or none."""
    if data.get("samples") is not None:
        try:
            return leaderboards.custom_samples(data.get("samples"), total, limit)
        except ValueError as e:
            raise _invalid(str(e)) from None
    return leaderboards.sample_players(total, limit) if data.get("fill", True) else []


@https_fn.on_call(timeout_sec=120)
def create_public_test(req: https_fn.CallableRequest) -> dict:
    """Admin only: a public link to one of the admin's decks, with its own copy of the questions."""
    uid = _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    deck = _owned_by(db, "decks", data.get("deckId"), uid, "ownerId", "That deck no longer exists.")
    try:
        limit = max(0, min(6 * 3600, int(data.get("timeLimitSec") or 0)))
    except (TypeError, ValueError):
        limit = 0
    questions, left_out = _test_questions_from(deck, bool(data.get("choicesOnly")))
    samples = _samples_from(data, len(questions), limit)
    ref = db.collection("publicTests").document(leaderboards.new_token())
    writer = db.bulk_writer()
    for i, q in enumerate(questions):
        q = {k: v for k, v in q.items() if k != "check"}
        writer.set(ref.collection("questions").document(f"{i:04d}"), {**q, "order": i})
    writer.close()
    ref.set({  # written last, so a link only works once its questions exist
        "ownerUid": uid,
        "deckId": deck.id,
        "deckTitle": deck.get("title") or "",
        "subject": subjects.of(deck.to_dict()),
        "total": len(questions),
        "timeLimitSec": limit,
        "samples": samples,
        "board": leaderboards.board([], samples),
        **_choices_fields(data, left_out),
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _public_row(db, ref.get())


@https_fn.on_call()
def set_public_samples(req: https_fn.CallableRequest) -> dict:
    """Admin only: puts the admin's own sample players on a link's leaderboard (samples), new made-up ones (fill), or
    takes them all off. Real players already on the board keep their places."""
    _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    test = _public_test(db, data.get("token"))
    samples = _samples_from({"fill": bool(data.get("fill")), "samples": data.get("samples")}, int(test.get("total") or 0), int(test.get("timeLimitSec") or 0))
    test.reference.update({"samples": samples})
    _refresh_board(db, test.reference)
    return _public_row(db, test.reference.get())


@https_fn.on_call()
def list_public_tests(req: https_fn.CallableRequest) -> dict:
    """Admin only: the public links, newest first, optionally for one deck."""
    _require_admin(req)
    db = firestore.client()
    deck_id = (req.data or {}).get("deckId")
    docs = [d for d in db.collection("publicTests").stream() if not deck_id or d.get("deckId") == deck_id]
    return {"tests": sorted((_public_row(db, d) for d in docs), key=lambda r: -(r["createdAt"] or 0))}


@https_fn.on_call()
def public_test_players(req: https_fn.CallableRequest) -> dict:
    """Admin only: everyone who played a public link, signed up or not, best first."""
    _require_admin(req)
    db = firestore.client()
    test = _public_test(db, (req.data or {}).get("token"))
    rows = [{
        "attempt": d.id,
        "name": a.get("name", ""),
        "status": a.get("status", "started"),
        "score": a.get("score"),
        "usedSec": a.get("usedSec"),
        "registered": bool(a.get("claimedUid")),
        "completedAt": a.get("completedAtMs"),
    } for d, a in ((d, d.to_dict()) for d in db.collection("publicAttempts").where("testId", "==", test.id).stream())]
    showing = {(r["name"], r["score"], r["usedSec"]) for r in test.get("board") or [] if r.get("sample")}
    rows += [{
        "attempt": s["id"],
        "name": s["name"],
        "status": "completed",
        "score": s["score"],
        "usedSec": s["usedSec"],
        "registered": False,
        "sample": True,
        "showing": (s["name"], s["score"], s["usedSec"]) in showing,
        "completedAt": None,
    } for s in test.get("samples") or []]
    rows.sort(key=lambda r: (r["status"] != "completed", -(r["score"] or 0), r["usedSec"] or 0, r["completedAt"] or 0))
    return {"players": rows}


@https_fn.on_call()
def remove_public_player(req: https_fn.CallableRequest) -> dict:
    """Admin only: takes one result (or one sample player) off a public link and its leaderboard, for a rude name, say."""
    _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    test = _public_test(db, data.get("token"))
    samples = test.get("samples") or []
    if any(s["id"] == data.get("attempt") for s in samples):
        test.reference.update({"samples": [s for s in samples if s["id"] != data.get("attempt")]})
        _refresh_board(db, test.reference)
        return {"ok": True}
    attempt = _public_attempt(db, test, data.get("attempt"))
    if attempt is None:
        raise _not_found("That result no longer exists.")
    attempt.reference.delete()
    _refresh_board(db, test.reference)
    return {"ok": True}


@https_fn.on_call(timeout_sec=120)
def delete_public_test(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    db = firestore.client()
    test = _public_test(db, (req.data or {}).get("token"))
    writer = db.bulk_writer()
    for a in db.collection("publicAttempts").where("testId", "==", test.id).stream():
        writer.delete(a.reference)
    writer.close()
    db.recursive_delete(test.reference)
    return {"ok": True}


@https_fn.on_call()
def open_public_test(req: https_fn.CallableRequest) -> dict:
    """No sign-in. With just the link: the test and its leaderboard. With start and a name: begins a new attempt.
    With an attempt token: carries on that attempt, or shows its result if it's finished."""
    db = firestore.client()
    data = req.data or {}
    test = _public_test(db, data.get("token"))
    meta = _public_meta(test)
    kept = _claimed_by(db, test, req.auth.uid if req.auth else None)
    if kept is not None:  # already on this leaderboard: their result, never a new try
        return {**meta, "attempt": kept.id, "result": _public_result(test, _test_questions(test.reference), kept.to_dict())}
    attempt = _public_attempt(db, test, data.get("attempt"))
    if attempt is None and not data.get("start"):
        return meta
    questions = _test_questions(test.reference)
    now = _now_ms()
    if attempt is None:
        name = leaderboards.clean_name(data.get("name"))
        if not name:
            raise _invalid("Enter your name. It's the name you'll have on the leaderboard.")
        attempts = db.collection("publicAttempts").where("testId", "==", test.id)
        if _count(attempts) >= leaderboards.MAX_ATTEMPTS:
            raise _denied("This test has been played as many times as it can be.")
        ref = db.collection("publicAttempts").document(leaderboards.new_token())
        a = {"testId": test.id, "name": name, "status": "started", "startedAtMs": now, "createdAt": firestore.SERVER_TIMESTAMP}
        ref.set(a)
        attempt_id = ref.id
    else:
        a, attempt_id = attempt.to_dict(), attempt.id
    if a.get("status") == "completed":
        return {**meta, "attempt": attempt_id, "result": _public_result(test, questions, a)}
    limit = int(meta["timeLimitSec"] or 0)
    elapsed = (now - int(a.get("startedAtMs") or now)) / 1000
    return {
        **meta,
        "attempt": attempt_id,
        "name": a.get("name", ""),
        "elapsedSec": elapsed,
        "remainingSec": max(0, limit - elapsed) if limit else None,
        "questions": [{
            "prompt": q.get("prompt", ""),
            "math": q.get("math", ""),
            "figure": q.get("figure"),
            "type": q.get("type", "numeric"),
            "choices": q.get("choices") or [],
            "answerCount": len(q.get("answerValues") or []) or 1,
            "pair": bool(q.get("pair")),
        } for q in questions],
    }


@https_fn.on_call()
def submit_public_test(req: https_fn.CallableRequest) -> dict:
    db = firestore.client()
    data = req.data or {}
    test = _public_test(db, data.get("token"))
    attempt = _public_attempt(db, test, data.get("attempt"))
    if attempt is None:
        raise _not_found("This attempt no longer exists. Open the test link again.")
    questions = _test_questions(test.reference)
    kept = _claimed_by(db, test, req.auth.uid if req.auth else None)
    if kept is not None and kept.id != attempt.id:  # a second try by a player already on the board isn't graded
        return {**_public_meta(test), "attempt": kept.id, "result": _public_result(test, questions, kept.to_dict())}
    ref = attempt.reference

    @firestore.transactional
    def run(transaction) -> dict:
        a = _txn_data(transaction, ref)
        if a.get("status") == "completed":
            return a  # a second tab or a retry: keep the first answers
        now = _now_ms()
        limit = int(test.get("timeLimitSec") or 0)
        used = (now - int(a.get("startedAtMs") or now)) / 1000
        answers = groups.clean_answers(data.get("answers"), len(questions))
        graded = groups.grade(questions, answers)
        changes = {
            "status": "completed",
            "answers": answers,
            "results": graded["results"],
            "score": graded["score"],
            "usedSec": round(min(used, limit) if limit else used),
            "times": groups.clean_times(data.get("times"), len(questions), used),
            "completedAtMs": now,
            "completedAt": firestore.SERVER_TIMESTAMP,
        }
        transaction.update(ref, changes)
        return {**a, **changes}

    a = run(db.transaction())
    return {**_public_meta(test), "attempt": attempt.id, "result": _public_result(test, questions, a)}


@https_fn.on_call()
def claim_public_test(req: https_fn.CallableRequest) -> dict:
    """Puts a finished result on the leaderboard under the signed-in account. A result is claimed by one account only,
    and an account claims one result per test: a later try (from another browser, say) isn't put on the board, and
    the player is sent to the result they already have there."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    data = req.data or {}
    test = _public_test(db, data.get("token"))
    attempt = _public_attempt(db, test, data.get("attempt"))
    if attempt is None or attempt.get("status") != "completed":
        raise _not_found("That result no longer exists.")
    kept = _claimed_by(db, test, uid)
    if kept is not None and kept.id != attempt.id:
        k = kept.to_dict()
        board = test.get("board") or []
        rank = leaderboards.rank_of(board, int(k.get("score") or 0), int(k.get("usedSec") or 0), int(k.get("completedAtMs") or 0))
        return {"saved": False, "already": True, "rank": rank}
    ref = attempt.reference

    @firestore.transactional
    def run(transaction) -> bool:
        a = _txn_data(transaction, ref)
        if a.get("claimedUid"):
            return a.get("claimedUid") == uid
        transaction.update(ref, {"claimedUid": uid, "ranked": True, "claimedAt": firestore.SERVER_TIMESTAMP})
        return True

    saved = run(db.transaction())
    board = _refresh_board(db, test.reference)
    a = attempt.to_dict()
    rank = leaderboards.rank_of(board, int(a.get("score") or 0), int(a.get("usedSec") or 0), int(a.get("completedAtMs") or 0))
    return {"saved": saved, "rank": rank}


@https_fn.on_request(memory=options.MemoryOption.MB_512, timeout_sec=30)
def public_test_page(req: https_fn.Request) -> https_fn.Response:
    """/p/TOKEN: the app, with the test's leaderboard in its link preview. /p/TOKEN/card.png?size=story: the card."""
    parts = [p for p in req.path.split("/") if p]
    rest = parts[parts.index("p") + 1:] if "p" in parts else []  # the emulator's URL has the function's name first
    token = rest[0] if rest else ""
    want_card = rest[1:] == ["card.png"]
    db = firestore.client()
    snap = db.collection("publicTests").document(_clean(token, 64)).get() if token else None
    t = snap.to_dict() if snap is not None and snap.exists else None
    host = challenges.public_host(req.headers.get("X-Forwarded-Host"), _SITE)

    if want_card:
        if t is None:
            return https_fn.Response("Not found", status=404)
        size = "story" if req.args.get("size") == "story" else "feed"
        return https_fn.Response(cards.render_board(t, size, host), mimetype="image/png", headers={"Cache-Control": "public, max-age=600, s-maxage=600"})

    try:
        page = _index_html()
    except Exception:  # Hosting unreachable: send the visitor to the same page without the preview
        return https_fn.Response(status=302, headers={"Location": f"/quiz/{token}"})
    if t is not None:
        # The card's address changes with the leaderboard, so a site that already fetched it shows the new one.
        version = f"?v={len(t.get('board') or [])}-{(t.get('board') or [{}])[0].get('score', 0)}"
        page = challenges.with_preview(
            page,
            leaderboards.headline(t),
            leaderboards.preview_description(t),
            f"https://{host}/p/{token}",
            f"https://{host}/p/{token}/card.png{version}",
        )
    return https_fn.Response(page, mimetype="text/html", headers={"Cache-Control": "public, max-age=0, s-maxage=300"})


# Question posts. The admin turns one question from a deck into a social media post (/q/TOKEN): a card picture of the
# question and a link. Visitors answer with no account, then try more of the deck; signing up saves the deck to their
# account. Each post keeps its own copy of the deck's questions, so it keeps working if the deck is deleted. Hosting
# sends /q/** to question_post_page (firebase.json).


def _question_post(db, token: object):
    token = _clean(token, 64)
    snap = db.collection("questionPosts").document(token).get() if token else None
    if snap is None or not snap.exists:
        raise _not_found("This question isn't available anymore.")
    return snap


def _post_row(doc) -> dict:
    p = doc.to_dict()
    return {
        "token": doc.id,
        "deckId": p.get("deckId"),
        "deckTitle": p.get("deckTitle", ""),
        "subject": subjects.of(p),
        "featured": p.get("featured", 0),
        "question": p.get("question") or {},
        "total": p.get("total", 0),
        "views": p.get("views", 0),
        "answers": p.get("answers", 0),
        "right": p.get("right", 0),
        "more": p.get("more", 0),
        "saved": p.get("saved", 0),
        "createdAt": _ms(p.get("createdAt")),
        "shareText": posts.share_text(p),
    }


@https_fn.on_call(timeout_sec=120)
def create_question_post(req: https_fn.CallableRequest) -> dict:
    """Admin only: a post of one question from one of the admin's decks, with its own copy of the deck's questions."""
    uid = _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    deck = _owned_by(db, "decks", data.get("deckId"), uid, "ownerId", "That deck no longer exists.")
    docs = sorted(deck.reference.collection("questions").stream(), key=lambda q: q.get("order") or 0)
    featured = next((i for i, d in enumerate(docs) if d.id == data.get("questionId")), None)
    if featured is None:
        raise _not_found("That question is no longer in the deck.")
    existing = db.collection("questionPosts").where("deckId", "==", deck.id)
    if _count(existing) >= posts.MAX_POSTS_PER_DECK:
        raise _invalid(f"A deck can have up to {posts.MAX_POSTS_PER_DECK} posts. Delete an old one first.")
    questions = [{k: v for k, v in d.to_dict().items() if k != "check"} for d in docs]
    ref = db.collection("questionPosts").document(posts.new_token())
    writer = db.bulk_writer()
    for i, q in enumerate(questions):
        writer.set(ref.collection("questions").document(f"{i:04d}"), {**q, "order": i})
    writer.close()
    d = deck.to_dict()
    ref.set({  # written last, so a link only works once its questions exist
        "ownerUid": uid,
        "deckId": deck.id,
        "deckTitle": d.get("title") or "",
        "subject": subjects.of(d),
        # What a visitor's saved copy of the deck is made from.
        "deck": {k: d.get(k) for k in ("title", "topic", "level", "difficulty", "topics")},
        "total": len(questions),
        "featured": featured,
        "question": posts.public_question(questions[featured], featured),
        "views": 0,
        "answers": 0,
        "right": 0,
        "more": 0,
        "saved": 0,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _post_row(ref.get())


@https_fn.on_call()
def list_question_posts(req: https_fn.CallableRequest) -> dict:
    """Admin only: the question posts, newest first, optionally for one deck."""
    _require_admin(req)
    db = firestore.client()
    deck_id = (req.data or {}).get("deckId")
    query = db.collection("questionPosts")
    docs = query.where("deckId", "==", deck_id).stream() if deck_id else query.stream()
    return {"posts": sorted((_post_row(d) for d in docs), key=lambda r: -(r["createdAt"] or 0))}


@https_fn.on_call(timeout_sec=120)
def delete_question_post(req: https_fn.CallableRequest) -> dict:
    """Admin only: the link stops working. Decks visitors already saved from it stay theirs."""
    _require_admin(req)
    db = firestore.client()
    post = _question_post(db, (req.data or {}).get("token"))
    db.recursive_delete(post.reference)
    return {"ok": True}


@https_fn.on_call()
def open_question_post(req: https_fn.CallableRequest) -> dict:
    """No sign-in: the posted question, and the rest of the deck in the order a visitor meets them, without answers."""
    db = firestore.client()
    post = _question_post(db, (req.data or {}).get("token"))
    p = post.to_dict()
    questions = _test_questions(post.reference)
    if (req.data or {}).get("count", True):
        post.reference.update({"views": firestore.Increment(1)})
    order = posts.play_order(len(questions), int(p.get("featured") or 0))
    return {
        "title": p.get("deckTitle", ""),
        "subject": subjects.of(p),
        "level": (p.get("deck") or {}).get("level", ""),
        "total": len(questions),
        "questions": [posts.public_question(questions[i], i) for i in order],
    }


@https_fn.on_call()
def check_post_answer(req: https_fn.CallableRequest) -> dict:
    """No sign-in: grades one answer and shows how the question is solved. Counts answers for the admin."""
    db = firestore.client()
    data = req.data or {}
    post = _question_post(db, data.get("token"))
    questions = _test_questions(post.reference)
    try:
        index = int(data.get("index"))
    except (TypeError, ValueError):
        index = -1
    if not 0 <= index < len(questions):
        raise _not_found("That question isn't in this deck.")
    answer = data.get("answer")
    answer = answer[:200] if isinstance(answer, str) else ""
    correct = groups.is_correct(questions[index], answer)
    p = post.to_dict()
    featured = index == int(p.get("featured") or 0)
    if featured:
        post.reference.update({"answers": firestore.Increment(1), **({"right": firestore.Increment(1)} if correct else {})})
        p["answers"] = int(p.get("answers") or 0) + 1
        p["right"] = int(p.get("right") or 0) + (1 if correct else 0)
    else:
        post.reference.update({"more": firestore.Increment(1)})
    return {"correct": correct, **posts.reveal(questions[index]), "rightRate": posts.right_rate(p) if featured else None}


@https_fn.on_call(timeout_sec=60)
def save_post_deck(req: https_fn.CallableRequest) -> dict:
    """Copies a question post's deck into the signed-in account, once per account. It doesn't count toward the plan's
    deck limit, since the visitor didn't build it."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    post = _question_post(db, (req.data or {}).get("token"))
    p = post.to_dict()
    if p.get("ownerUid") == uid:
        return {"deckId": p.get("deckId"), "saved": False}
    ref = db.collection("decks").document(f"{post.id}_{uid}")
    if ref.get().exists:
        return {"deckId": ref.id, "saved": False}
    questions = _test_questions(post.reference)
    meta = p.get("deck") or {}
    batch = db.batch()
    for i, q in enumerate(questions):
        batch.set(ref.collection("questions").document(f"{i:04d}"), {**q, "order": i})
    batch.set(ref, {  # in the same batch, so the deck never shows up without its questions
        "ownerId": uid,
        "title": meta.get("title") or p.get("deckTitle") or f"{subjects.of(p)} deck",
        "subject": subjects.of(p),
        "topic": meta.get("topic") or "",
        "level": meta.get("level") or "",
        "difficulty": meta.get("difficulty") or "Mixed",
        "topics": meta.get("topics") or [],
        "questionCount": len(questions),
        "source": "ai",
        "fromPost": post.id,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    batch.commit()
    post.reference.update({"saved": firestore.Increment(1)})
    return {"deckId": ref.id, "saved": True}


@https_fn.on_request(memory=options.MemoryOption.MB_512, timeout_sec=30)
def question_post_page(req: https_fn.Request) -> https_fn.Response:
    """/q/TOKEN: the app, with the question in its link preview. /q/TOKEN/card.png?size=story: the question card."""
    parts = [p for p in req.path.split("/") if p]
    rest = parts[parts.index("q") + 1:] if "q" in parts else []  # the emulator's URL has the function's name first
    token = rest[0] if rest else ""
    want_card = rest[1:] == ["card.png"]
    db = firestore.client()
    snap = db.collection("questionPosts").document(_clean(token, 64)).get() if token else None
    p = snap.to_dict() if snap is not None and snap.exists else None
    host = challenges.public_host(req.headers.get("X-Forwarded-Host"), _SITE)

    if want_card:
        if p is None:
            return https_fn.Response("Not found", status=404)
        size = "story" if req.args.get("size") == "story" else "feed"
        # The question never changes, so the card can be kept a day.
        return https_fn.Response(cards.render_question(p, size, host), mimetype="image/png", headers={"Cache-Control": "public, max-age=86400, s-maxage=86400"})

    try:
        page = _index_html()
    except Exception:  # Hosting unreachable: send the visitor to the same page without the preview
        return https_fn.Response(status=302, headers={"Location": f"/question/{token}"})
    if p is not None:
        page = challenges.with_preview(
            page,
            posts.headline(p),
            posts.preview_description(p),
            f"https://{host}/q/{token}",
            f"https://{host}/q/{token}/card.png",
        )
    return https_fn.Response(page, mimetype="text/html", headers={"Cache-Control": "public, max-age=0, s-maxage=300"})


# Problem reports. A signed-in user writes to the admin; either side can keep writing back.
MAX_OPEN_REPORTS = 10


def _report_row(doc) -> dict:
    r = doc.to_dict()
    return {
        "id": doc.id,
        "uid": r.get("uid"),
        "email": r.get("email", ""),
        "displayName": r.get("displayName", ""),
        "page": r.get("page", ""),
        "status": r.get("status", "open"),
        "thread": list(r.get("thread") or []),
        "userRead": bool(r.get("userRead", True)),
        "createdAt": _ms(r.get("createdAt")),
        "updatedAt": _ms(r.get("updatedAt")),
    }


@https_fn.on_call()
def report_problem(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    data = req.data or {}
    db = firestore.client()
    account = _load_account(db, req)
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    text = _clean(data.get("message"), accounts.MAX_MESSAGE)
    if not text:
        raise _invalid("Tell us what went wrong.")
    reports = db.collection("reports")
    if sum(1 for r in reports.where("uid", "==", uid).stream() if r.get("status") != "resolved") >= MAX_OPEN_REPORTS:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.RESOURCE_EXHAUSTED, "You have several reports open. Add to one of those instead.")
    token = req.auth.token or {}
    ref = reports.document()
    ref.set({
        "uid": uid,
        "email": token.get("email") or account.get("email", ""),
        "displayName": token.get("name") or account.get("displayName", ""),
        "page": _clean(data.get("page"), 200),
        "status": "open",
        "thread": [{"from": "student", "text": text, "at": _now_ms()}],
        "userRead": True,
        "createdAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return _report_row(ref.get())


@https_fn.on_call()
def list_reports(req: https_fn.CallableRequest) -> dict:
    """The user's own reports (markRead clears the reply notification), or every report for the admin."""
    uid = _require_user(req)
    db = firestore.client()
    reports = db.collection("reports")
    if accounts.is_admin(req.auth.token):
        docs = list(reports.order_by("createdAt", direction=firestore.Query.DESCENDING).limit(200).stream())
    else:
        docs = list(reports.where("uid", "==", uid).stream())
        if (req.data or {}).get("markRead"):
            for d in docs:
                if not d.to_dict().get("userRead", True):
                    d.reference.update({"userRead": True})
    return {"reports": sorted((_report_row(d) for d in docs), key=lambda r: -(r["updatedAt"] or 0))}


@https_fn.on_call()
def reply_report(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    data = req.data or {}
    text = _clean(data.get("text"), accounts.MAX_MESSAGE)
    if not text:
        raise _invalid("Write a message first.")
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    snap = _owned_report(db, data.get("id"), uid)
    snap.reference.update({
        "status": "open",  # back in the admin's queue
        "thread": list(snap.get("thread") or []) + [{"from": "student", "text": text, "at": _now_ms()}],
        "userRead": True,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return {"ok": True}


def _owned_report(db, report_id, uid: str | None):
    """A report by id; for a user, only their own. Someone else's looks the same as a missing one."""
    report_id = _clean(report_id, 128)
    snap = db.collection("reports").document(report_id).get() if report_id else None
    if snap is None or not snap.exists or (uid is not None and snap.get("uid") != uid):
        raise _not_found("That report no longer exists.")
    return snap


@https_fn.on_call()
def admin_reply_report(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    data = req.data or {}
    text = _clean(data.get("text"), accounts.MAX_MESSAGE)
    resolve = bool(data.get("resolve"))
    if not text and not resolve:
        raise _invalid("Write a reply first.")
    db = firestore.client()
    snap = _owned_report(db, data.get("id"), None)
    message = {"from": "admin", "text": text, "at": _now_ms(), **({"resolved": True} if resolve else {})}
    snap.reference.update({
        "status": "resolved" if resolve else "replied",
        "thread": list(snap.get("thread") or []) + [message],
        "userRead": False,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return {"ok": True}


# Promotions. The admin offers a bigger plan for a few months; the user accepts it when they next sign in.


def _open_offers(db, uid: str) -> list:
    offers = db.collection("promotions").where("uid", "==", uid).where("status", "==", "offered").stream()
    return sorted(offers, key=lambda d: -(_ms(d.get("createdAt")) or 0))


def _offer_row(doc) -> dict:
    r = doc.to_dict()
    return {
        "id": doc.id,
        "plan": r.get("plan"),
        "planLabel": accounts.PLANS[r["plan"]].label if r.get("plan") in accounts.PLANS else r.get("plan"),
        "months": r.get("months"),
        "note": r.get("note", ""),
        "createdAt": _ms(r.get("createdAt")),
    }


def _withdraw_offers(db, uid: str) -> None:
    for d in _open_offers(db, uid):
        d.reference.update({"status": "withdrawn", "updatedAt": firestore.SERVER_TIMESTAMP})


@https_fn.on_call()
def admin_offer_promotion(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    data = req.data or {}
    uid = _clean(data.get("uid"), 128)
    try:
        user = auth.get_user(uid) if uid else None
    except auth.UserNotFoundError:
        user = None
    if user is None:
        raise _not_found("That account doesn't exist.")
    if accounts.is_admin({"email": user.email, "email_verified": user.email_verified}):
        raise _invalid("The admin account has no limits to promote.")
    db = firestore.client()
    ref = _account_ref(db, uid)
    snap = ref.get()
    account = snap.to_dict() if snap.exists else accounts.new_account(user.email or "", user.display_name or "")
    if not snap.exists:
        ref.set({**account, "createdAt": firestore.SERVER_TIMESTAMP})
    try:
        plan, months = accounts.check_promotion(account, data.get("plan"), data.get("months"))
    except AccessDenied as e:
        raise _invalid(str(e))
    _withdraw_offers(db, uid)  # one offer at a time; a new one replaces the old
    offer = db.collection("promotions").document()
    offer.set({
        "uid": uid,
        "email": user.email or "",
        "plan": plan,
        "months": months,
        "note": _clean(data.get("note"), 300),
        "status": "offered",
        "createdAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP,
    })
    return _offer_row(offer.get())


@https_fn.on_call()
def admin_end_promotion(req: https_fn.CallableRequest) -> dict:
    """Withdraws an offer that hasn't been accepted and ends a running promotion now."""
    _require_admin(req)
    uid = _clean((req.data or {}).get("uid"), 128)
    if not uid:
        raise _invalid("Pick an account.")
    db = firestore.client()
    _withdraw_offers(db, uid)
    ref = _account_ref(db, uid)
    snap = ref.get()
    promo = accounts.active_promo(snap.to_dict()) if snap.exists else None
    if promo:
        ref.update({"promo.endsAt": _now_ms(), "updatedAt": firestore.SERVER_TIMESTAMP})
        if promo.get("promotionId"):
            db.collection("promotions").document(promo["promotionId"]).set({"status": "ended", "endedAt": firestore.SERVER_TIMESTAMP}, merge=True)
    return {"ok": True}


@https_fn.on_call()
def respond_promotion(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    data = req.data or {}
    accept = bool(data.get("accept"))
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    offer_id = _clean(data.get("id"), 128)
    if not offer_id:
        raise _invalid("Pick an offer.")
    offer_ref = db.collection("promotions").document(offer_id)
    account_ref = _account_ref(db, uid)

    @firestore.transactional
    def run(transaction) -> dict:
        offer = _txn_data(transaction, offer_ref)
        if offer.get("uid") != uid or offer.get("status") != "offered":
            raise _not_found("That offer is no longer available.")
        if not accept:
            transaction.update(offer_ref, {"status": "declined", "updatedAt": firestore.SERVER_TIMESTAMP})
            return {"accepted": False}
        now = _now_ms()
        ends = accounts.add_months(now, int(offer["months"]))
        transaction.update(account_ref, {
            "promo": {"plan": offer["plan"], "months": int(offer["months"]), "startedAt": now, "endsAt": ends, "promotionId": offer_id},
            "updatedAt": firestore.SERVER_TIMESTAMP,
        })
        transaction.update(offer_ref, {"status": "accepted", "acceptedAt": firestore.SERVER_TIMESTAMP, "endsAt": ends, "updatedAt": firestore.SERVER_TIMESTAMP})
        return {"accepted": True, "endsAt": ends}

    return run(db.transaction())


# Offer codes. The admin makes a code for Pro or Pro Max for some months, with a last day to redeem it, and sends it
# with the /join link. Redeeming sets the account's promo (see offers.py), so the old plan is back when it ends.


def _offer_code_row(doc, now: int) -> dict:
    r = doc.to_dict()
    return {
        "code": doc.id,
        "plan": r.get("plan"),
        "planLabel": accounts.PLANS[r["plan"]].label if r.get("plan") in accounts.PLANS else r.get("plan"),
        "months": int(r.get("months") or 0),
        "redeemBy": int(r.get("redeemBy") or 0),
        "redeemByDay": r.get("redeemByDay", ""),
        "maxUses": int(r.get("maxUses") or 0),
        "uses": int(r.get("uses") or 0),
        "note": r.get("note", ""),
        "status": offers.offer_status(r, now),
        "createdAt": _ms(r.get("createdAt")),
    }


@https_fn.on_call()
def admin_create_offer_code(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    data = req.data or {}
    try:
        fields = offers.check_new_offer(data, _now_ms())
    except AccessDenied as e:
        raise _invalid(str(e))
    db = firestore.client()
    wanted = str(data.get("code") or "").strip()
    if wanted:
        code = offers.clean_code(wanted)
        if not code:
            raise _invalid("A custom code needs 4 to 24 letters, digits or dashes, such as FALL-2026.")
        ref = db.collection("offerCodes").document(code)
        if ref.get().exists:
            raise _invalid("That code is already taken. Pick another one.")
    else:
        for _ in range(5):
            code = offers.new_code()
            ref = db.collection("offerCodes").document(code)
            if not ref.get().exists:
                break
        else:
            raise _invalid("Couldn't make a new code. Try again.")
    ref.set({**fields, "uses": 0, "disabled": False, "createdAt": firestore.SERVER_TIMESTAMP})
    return _offer_code_row(ref.get(), _now_ms())


@https_fn.on_call()
def admin_list_offer_codes(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    db = firestore.client()
    now = _now_ms()
    rows = [_offer_code_row(d, now) for d in db.collection("offerCodes").stream()]
    rows.sort(key=lambda r: -(r["createdAt"] or 0))
    for row in rows:
        reds = db.collection("offerCodes").document(row["code"]).collection("redemptions").stream()
        row["redemptions"] = sorted(
            ({"email": d.get("email") or "", "at": _ms(d.get("redeemedAt")), "endsAt": d.get("endsAt")} for d in reds),
            key=lambda x: -(x["at"] or 0),
        )
    sends: dict[str, list] = {}
    for d in db.collection("offerSends").stream():
        r = d.to_dict()
        sends.setdefault(r.get("code"), []).append(
            {"email": r.get("email", ""), "at": _ms(r.get("sentAt")), "seen": bool(r.get("seenAt")), "hidden": bool(r.get("dismissed"))}
        )
    for row in rows:
        row["sends"] = sorted(sends.get(row["code"], []), key=lambda x: -(x["at"] or 0))
    return {"codes": rows}


@https_fn.on_call()
def admin_set_offer_code(req: https_fn.CallableRequest) -> dict:
    """Turns a code off or back on, or deletes one nobody has redeemed. People who already redeemed it keep their plan."""
    _require_admin(req)
    data = req.data or {}
    code = offers.clean_code(data.get("code"))
    db = firestore.client()
    ref = db.collection("offerCodes").document(code) if code else None
    snap = ref.get() if ref else None
    if not snap or not snap.exists:
        raise _not_found("That code doesn't exist.")
    if data.get("delete"):
        if int(snap.get("uses") or 0) > 0:
            raise _invalid("Someone has redeemed this code, so it can only be turned off, not deleted.")
        for d in db.collection("offerSends").where("code", "==", code).stream():
            d.reference.delete()
        ref.delete()
        return {"deleted": True}
    ref.update({"disabled": not bool(data.get("active")), "updatedAt": firestore.SERVER_TIMESTAMP})
    return _offer_code_row(ref.get(), _now_ms())


@https_fn.on_call()
def check_offer_code(req: https_fn.CallableRequest) -> dict:
    """No sign-in: the /join page checks a code before making the account, so an expired code says so up front."""
    code = offers.clean_code((req.data or {}).get("code"))
    if not code:
        raise _invalid(offers.INVALID)
    snap = firestore.client().collection("offerCodes").document(code).get()
    offer = snap.to_dict() if snap.exists else None
    try:
        offers.check_offer(offer, _now_ms())
    except AccessDenied as e:
        raise _invalid(str(e))
    return offers.public_offer(code, offer)


@https_fn.on_call()
def redeem_offer_code(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    code = offers.clean_code((req.data or {}).get("code"))
    if not code:
        raise _invalid(offers.INVALID)
    db = firestore.client()
    _load_account(db, req)  # makes the account if this is a brand new sign-in
    admin = accounts.is_admin(req.auth.token)
    offer_ref = db.collection("offerCodes").document(code)
    used_ref = offer_ref.collection("redemptions").document(uid)
    account_ref = _account_ref(db, uid)
    email = (req.auth.token or {}).get("email", "")

    @firestore.transactional
    def run(transaction) -> dict:
        offer_snap = offer_ref.get(transaction=transaction)
        used = used_ref.get(transaction=transaction).exists
        account = _txn_data(transaction, account_ref)
        offer = offer_snap.to_dict() if offer_snap.exists else None
        now = _now_ms()
        offers.check_redeem(offer, account, used, admin, now)
        promo = offers.promo_from(code, offer, now)
        transaction.update(account_ref, {"promo": promo, "updatedAt": firestore.SERVER_TIMESTAMP})
        transaction.set(used_ref, {"uid": uid, "email": email, "redeemedAt": firestore.SERVER_TIMESTAMP, "endsAt": promo["endsAt"]})
        transaction.update(offer_ref, {"uses": firestore.Increment(1)})
        return {"plan": promo["plan"], "planLabel": accounts.PLANS[promo["plan"]].label, "months": promo["months"], "endsAt": promo["endsAt"],
                "basePlanLabel": accounts.PLANS[accounts.base_plan_id(account)].label}

    try:
        return run(db.transaction())
    except AccessDenied as e:
        raise _invalid(str(e))


@https_fn.on_call()
def admin_send_offer_code(req: https_fn.CallableRequest) -> dict:
    """Sends an active code to accounts and email addresses. Each person sees it on their home page when they next sign in
    (people without an account see it once they sign up with that email), with buttons to share it with friends.
    No email is sent from here; the admin's page offers a ready-made email for people who don't have an account yet."""
    _require_admin(req)
    data = req.data or {}
    code = offers.clean_code(data.get("code"))
    db = firestore.client()
    snap = db.collection("offerCodes").document(code).get() if code else None
    if not snap or not snap.exists:
        raise _not_found("That code doesn't exist.")
    try:
        offers.check_offer(snap.to_dict(), _now_ms())
        emails, bad = offers.parse_emails(data.get("emails"))
    except AccessDenied as e:
        raise _invalid(str(e))
    note = _clean(data.get("note"), 300)
    with_account, without = [], []
    for i in range(0, len(emails), 100):
        found = auth.get_users([auth.EmailIdentifier(e) for e in emails[i:i + 100]]).users
        known = {(u.email or "").lower() for u in found}
        for e in emails[i:i + 100]:
            (with_account if e in known else without).append(e)
    batch, n = db.batch(), 0
    for e in emails:
        batch.set(db.collection("offerSends").document(offers.send_id(code, e)), {
            "code": code,
            "email": e,
            "note": note,
            "hasAccount": e in with_account,
            "sentAt": firestore.SERVER_TIMESTAMP,
            "seenAt": None,
            "dismissed": False,
        })
        n += 1
        if n == 400:
            batch.commit()
            batch, n = db.batch(), 0
    if n:
        batch.commit()
    return {"sent": len(emails), "withAccount": with_account, "withoutAccount": without, "invalid": bad}


def _shared_offers(db, req, account: dict) -> list[dict]:
    """Codes the admin sent to this person's email that still work, newest first; marks them seen."""
    email = ((req.auth.token or {}).get("email") or "").lower()
    if not email:
        return []
    now = _now_ms()
    out = []
    for d in db.collection("offerSends").where("email", "==", email).stream():
        s = d.to_dict()
        if s.get("dismissed"):
            continue
        code_ref = db.collection("offerCodes").document(s.get("code", "-"))
        snap = code_ref.get()
        offer = snap.to_dict() if snap.exists else None
        if not offer or offers.offer_status(offer, now) != "active":
            continue
        if not s.get("seenAt"):
            d.reference.update({"seenAt": firestore.SERVER_TIMESTAMP})
        public = offers.public_offer(snap.id, offer)
        used = code_ref.collection("redemptions").document(req.auth.uid).get().exists
        out.append({
            **public,
            "id": d.id,
            "note": s.get("note", ""),
            "sentAt": _ms(s.get("sentAt")),
            "link": f"https://mathsprint.org/join?code={snap.id}",
            "shareText": offers.share_text(public),
            "redeemed": used,
            "redeemHint": offers.redeem_hint(offer, account, used, now),
        })
    return sorted(out, key=lambda r: -(r["sentAt"] or 0))


@https_fn.on_call()
def dismiss_offer_send(req: https_fn.CallableRequest) -> dict:
    """Hides a code the admin sent from this person's home page."""
    _require_user(req)
    db = firestore.client()
    ref = db.collection("offerSends").document(_clean((req.data or {}).get("id"), 128) or "-")
    snap = ref.get()
    email = ((req.auth.token or {}).get("email") or "").lower()
    if not snap.exists or not email or snap.get("email") != email:
        raise _not_found("That offer is no longer here.")
    ref.update({"dismissed": True, "dismissedAt": firestore.SERVER_TIMESTAMP})
    return {"ok": True}


@https_fn.on_call()
def accept_terms(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    if (req.data or {}).get("version") != offers.TERMS_VERSION:
        raise _invalid("These terms have been updated. Reload the page to see the latest version.")
    db = firestore.client()
    _load_account(db, req)
    _account_ref(db, uid).set(_terms_fields("prompt"), merge=True)
    return {"ok": True, "version": offers.TERMS_VERSION}


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=300)
def edit_question(req: https_fn.CallableRequest) -> dict:
    """Saves the owner's edit to one question, after checking its answer. The edit can redraw, upload or remove the
    question's picture (see editing.py). People the deck is shared with see the edit; tests, challenges, public links
    and posts already made from the deck keep their own copy of the questions."""
    import editing  # slow to load (SymPy, anthropic); see generate_deck

    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    question_id = _clean(data.get("questionId"), 128)
    ref = deck.reference.collection("questions").document(question_id) if question_id else None
    snap = ref.get() if ref else None
    if snap is None or not snap.exists:
        raise _not_found("That question no longer exists.")
    old = snap.to_dict()
    try:
        new = editing.apply_edit(old, data)
    except editing.EditError as e:
        raise _invalid(str(e))
    d = deck.to_dict()
    note = editing.redraw_note(data)
    if note is not None and not subjects.is_math(subjects.of(d)):
        raise _invalid("Graphs and diagrams can be drawn only in math decks. Upload your own picture instead.")
    if note is not None or editing.needs_check(old, new):
        from generator import GenerationError

        try:
            if note is not None:
                new["figure"] = editing.redraw({**old, **new}, note, None)
            verdict = editing.verify({**old, **new}, subjects.of(d), d.get("level", ""), None)
        except editing.EditError as e:
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, str(e))
        except GenerationError as e:
            message = f"{e} ({e.detail})" if accounts.is_admin(req.auth.token) and e.detail else str(e)
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.UNAVAILABLE, message)
        finally:
            _record_spend(db)
        if not verdict.ok:
            raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, verdict.message)
        new["check"] = verdict.check
        new["verified"] = True
    ref.update({**new, "editedAt": firestore.SERVER_TIMESTAMP})
    # Only the edited fields: the app merges them into the question it shows.
    return {"question": {k: v for k, v in new.items() if k != "check"}, "checked": "check" in new}


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=300)
def add_question(req: https_fn.CallableRequest) -> dict:
    """Adds the owner's own question to the end of their deck, after checking its answer the way edits are checked.
    Like edits, it doesn't reach tests, challenges, public links or posts already made from the deck."""
    import editing  # slow to load (SymPy, anthropic); see generate_deck
    from generator import GenerationError

    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    d = deck.to_dict()
    subject = subjects.of(d)
    existing = [q.get("order") or 0 for q in deck.reference.collection("questions").select(["order"]).stream()]
    if len(existing) >= editing.MAX_QUESTIONS:
        raise _invalid(f"A deck can have at most {editing.MAX_QUESTIONS} questions. Delete one first, or start a new deck.")
    try:
        new = editing.new_question(data, subjects.is_math(subject), bool(d.get("choicesOnly")))
    except editing.EditError as e:
        raise _invalid(str(e))
    note = editing.redraw_note(data)
    if note is not None and not subjects.is_math(subject):
        raise _invalid("Graphs and diagrams can be drawn only in math decks. Upload your own picture instead.")
    try:
        if note is not None:
            new["figure"] = editing.redraw(new, note, None)
        verdict = editing.verify(new, subject, d.get("level", ""), None)
    except editing.EditError as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, str(e))
    except GenerationError as e:
        message = f"{e} ({e.detail})" if accounts.is_admin(req.auth.token) and e.detail else str(e)
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.UNAVAILABLE, message)
    finally:
        _record_spend(db)
    if not verdict.ok:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, verdict.message)
    saved = {**new, "order": max(existing, default=-1) + 1, "check": verdict.check, "verified": True, "addedByOwner": True}
    ref = deck.reference.collection("questions").document()
    batch = db.batch()
    batch.set(ref, {**saved, "createdAt": firestore.SERVER_TIMESTAMP})
    batch.update(deck.reference, {"questionCount": firestore.Increment(1)})
    batch.commit()
    return {"question": {"id": ref.id, **{k: v for k, v in saved.items() if k != "check"}}}


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=1800, memory=options.MemoryOption.GB_1)
def add_ai_questions(req: https_fn.CallableRequest) -> dict:
    """Has Claude write more questions for the owner's deck with the settings it was made with, checked like a new
    deck's, and adds the ones that pass to its end. It's the same deck, so the plan's deck count and access code don't
    come into it; the deck can't grow past the plan's questions per deck. Progress goes to deckProgress like a build.
    A PDF deck's PDF wasn't kept: the owner may upload it again (`pdf`), or the questions follow the deck as it is."""
    from generator import DeckRequest, GenerationError, Progress, existing_lines

    uid = _require_user(req)
    admin = accounts.is_admin(req.auth.token)
    db = firestore.client()
    account = _load_account(db, req)
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended. Contact the person who runs MathSprint.")
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    d = deck.to_dict()
    current = sorted((q.to_dict() for q in deck.reference.collection("questions").stream()), key=lambda q: q.get("order") or 0)
    left, most = more_questions.room(account, admin, len(current))
    if left <= 0:
        raise _invalid(f"This deck has {len(current)} questions, the most your plan allows in one deck ({most}). Delete some first, or start a new deck.")
    count = more_questions.count_to_add(data.get("count"), left)
    pdf = _pdf_bytes(data.get("pdf")) if d.get("sourcePdf") else None
    request = DeckRequest(**more_questions.settings(d, count), existing=existing_lines(current))
    progress_ref = _progress_ref(db, uid, data.get("progressId"), count, pdf is not None)
    if progress_ref is not None:
        request.progress = Progress(count, lambda snap: progress_ref.set({**snap, "updatedAt": firestore.SERVER_TIMESTAMP}, merge=True))
    try:
        from generator import generate_deck as _generate

        if pdf is not None:
            from generator import read_pdf

            request.source = read_pdf(pdf, request.topic, subject=request.subject).summary
            if request.progress:
                request.progress.set_stage("writing")
        result = _generate(request)
        if request.progress:
            request.progress.set_stage("saving")
        docs, dropped = _question_docs(result, request)
        # Count again just before saving: another batch or a hand-added question may have landed meanwhile.
        orders = [q.get("order") or 0 for q in deck.reference.collection("questions").select(["order"]).stream()]
        have = len(orders)
        room_now, _ = more_questions.room(account, admin, have)
        if len(docs) > room_now:
            dropped += len(docs) - room_now
            docs = docs[:room_now]
        if not docs:
            raise GenerationError(f"This deck is already at the most your plan allows in one deck ({most}).")
        start = max(orders, default=-1) + 1
        batch = db.batch()
        for i, q in enumerate(docs):
            batch.set(deck.reference.collection("questions").document(), {**q, "order": start + i, "addedByClaude": True, "createdAt": firestore.SERVER_TIMESTAMP})
        batch.update(deck.reference, {"questionCount": have + len(docs)})
        batch.commit()
        if request.progress:
            request.progress.end(deckId=deck.id, added=len(docs), dropped=dropped)
        return {"deckId": deck.id, "added": len(docs), "dropped": dropped, "questionCount": have + len(docs)}
    except Exception as e:
        if isinstance(e, GenerationError):
            message = f"{e} ({e.detail})" if admin and e.detail else str(e)
            code = https_fn.FunctionsErrorCode.FAILED_PRECONDITION
        else:
            log.exception("add_ai_questions failed for deck %s", deck.id)
            detail = f" ({type(e).__name__}: {e})" if admin else ""
            message, code = f"The questions couldn't be added. Try again.{detail}", https_fn.FunctionsErrorCode.INTERNAL
        if request.progress:
            request.progress.end(error=message)
        raise https_fn.HttpsError(code, message)
    finally:
        _record_spend(db)


@https_fn.on_call(timeout_sec=60)
def delete_question(req: https_fn.CallableRequest) -> dict:
    """Deletes one question from the owner's deck. Practice sessions that had it keep their answers and score, and show
    the rest of their questions; tests, challenges, public links and posts already made keep their own copy."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    question_id = _clean(data.get("questionId"), 128)
    ref = deck.reference.collection("questions").document(question_id) if question_id else None
    if ref is None or not ref.get().exists:
        raise _not_found("That question no longer exists.")
    left = int(deck.reference.collection("questions").count(alias="n").get()[0][0].value)
    if left <= 1:
        raise _invalid("This is the deck's only question. Add another one first, or delete the deck.")
    batch = db.batch()
    batch.delete(ref)
    batch.update(deck.reference, {"questionCount": left - 1})
    batch.commit()
    return {"questionCount": left - 1}


@https_fn.on_call(timeout_sec=120)
def delete_deck(req: https_fn.CallableRequest) -> dict:
    """Deletes a deck, its questions and its practice sessions. decksCreated is left alone: a deleted deck still counts
    toward the plan. Tests already assigned from it keep working on their own copy of the questions."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    deck = _owned(db, "decks", (req.data or {}).get("deckId"), uid, "That deck no longer exists.")
    # Everyone's sessions, the owner's and those of people it was shared with: without the deck they can't be opened.
    sessions = list(db.collection("sessions").where("deckId", "==", deck.id).stream())
    writer = db.bulk_writer()
    for s in sessions:
        writer.delete(s.reference)
    writer.close()
    db.recursive_delete(deck.reference)  # with its questions and share records
    return {"ok": True, "sessions": sum(1 for s in sessions if s.get("ownerId") == uid)}


@https_fn.on_call(timeout_sec=30)
def list_public_decks(req: https_fn.CallableRequest) -> dict:
    """The decks the admin made public, for the sign-in page and its practice setup. Anyone can call it, signed in or
    not, so it returns only what a deck card shows (no owner or sharing details, and no questions)."""
    db = firestore.client()
    rows = [(d.id, d.to_dict()) for d in db.collection("decks").where("public", "==", True).stream()]
    return {"decks": public_decks.cards(rows)}


@https_fn.on_call()
def set_teacher(req: https_fn.CallableRequest) -> dict:
    """The account owner says whether they're a teacher: asked right after sign-up, and changed any time from the
    profile menu. A teacher account gets teacher tools, starting with the teacher certification exams section."""
    _require_user(req)
    db = firestore.client()
    _load_account(db, req)  # creates the account if this is its first call
    on = (req.data or {}).get("isTeacher") is True
    _account_ref(db, req.auth.uid).set({"isTeacher": on, "teacherAsked": True, "teacherSetAt": firestore.SERVER_TIMESTAMP}, merge=True)
    return {"isTeacher": on}


@https_fn.on_call()
def list_teacher_exams(req: https_fn.CallableRequest) -> dict:
    """The teacher certification exams page: every exam with its content categories, which exams each state uses, and
    the decks the admin built for them. Only for teacher accounts and the admin."""
    _require_user(req)
    db = firestore.client()
    account = _load_account(db, req)
    if not (accounts.is_teacher(account) or accounts.is_admin(req.auth.token)):
        raise _denied("Teacher exam prep is for teacher accounts. Turn on teacher tools in your profile menu.")
    if account.get("status") == "suspended":
        raise _denied("Your account is suspended.")
    rows = [(d.id, d.to_dict()) for d in db.collection("decks").where("certExam", ">", "").stream()]
    if accounts.is_admin(req.auth.token):
        # Exam decks used to be public too; they're teacher-only now, so take them off students' public lists.
        for i, d in rows:
            if d.get("public") is True:
                db.collection("decks").document(i).update({"public": False})
    decks = [public_decks.card(i, d) for i, d in rows
             if public_decks.is_cert(d) and teacher_exams.is_exam(d.get("certExam")) and int(d.get("questionCount") or 0) > 0]
    decks.sort(key=lambda c: c["createdAt"])  # oldest first, so an exam's decks keep their order as more are added
    return {**teacher_exams.catalog(), "decks": decks}


@https_fn.on_call(timeout_sec=120)
def duplicate_deck(req: https_fn.CallableRequest) -> dict:
    """Copies one of the caller's decks, with its questions, as a new deck of theirs named "<name> (copy)". No Claude
    call, so it doesn't count toward the plan's decks. Practice history and sharing stay with the original."""
    uid = _require_user(req)
    db = firestore.client()
    if _load_account(db, req).get("status") == "suspended":
        raise _denied("Your account is suspended.")
    deck = _owned(db, "decks", (req.data or {}).get("deckId"), uid, "That deck no longer exists.")
    fields = copies.copy_fields(deck.to_dict(), deck.id, uid)
    questions = list(deck.reference.collection("questions").stream())
    ref = db.collection("decks").document()
    writes = [(ref.collection("questions").document(q.id), q.to_dict()) for q in questions]
    # The deck goes in the last batch, so it never shows up without its questions (a deck has well under 400).
    writes.append((ref, {**fields, "questionCount": len(questions), "createdAt": firestore.SERVER_TIMESTAMP}))
    for start in range(0, len(writes), 400):
        batch = db.batch()
        for doc_ref, data in writes[start:start + 400]:
            batch.set(doc_ref, data)
        batch.commit()
    return {"deckId": ref.id, "title": fields["title"]}


# Sharing a deck with another registered user. The deck's sharedWith list holds their uids, which the Firestore rules
# use to let them read it; decks/{id}/shares/{uid} keeps each email for the owner, and only these functions read it.


def _share_row(doc) -> dict:
    r = doc.to_dict()
    return {"uid": doc.id, "email": r.get("email", ""), "name": r.get("name", ""), "sharedAt": _ms(r.get("sharedAt"))}


def _deck_shares(deck) -> list[dict]:
    rows = [_share_row(d) for d in deck.reference.collection("shares").stream()]
    rows.sort(key=lambda r: r["sharedAt"] or 0)
    return rows


@https_fn.on_call()
def share_deck(req: https_fn.CallableRequest) -> dict:
    """Shares one of the caller's decks with the registered user who has the given email."""
    uid = _require_user(req)
    db = firestore.client()
    account = _load_account(db, req)
    try:
        sharing.check_can_share_decks(account, accounts.is_admin(req.auth.token))
    except AccessDenied as e:
        raise _denied(str(e))
    data = req.data or {}
    deck = _owned(db, "decks", data.get("deckId"), uid, "That deck no longer exists.")
    try:
        email = sharing.clean_share_email(data.get("email"), (req.auth.token or {}).get("email", ""))
    except AccessDenied as e:
        raise _invalid(str(e))
    try:
        user = auth.get_user_by_email(email)
    except auth.UserNotFoundError:
        raise _not_found("No MathSprint account uses that email. Check the address, or invite them to join first.")
    if user.disabled:
        raise _invalid("That account can't receive decks right now.")
    try:
        new = sharing.check_can_share(uid, user.uid, list(deck.to_dict().get("sharedWith") or []))
    except AccessDenied as e:
        raise _invalid(str(e))
    if new:
        who = req.auth.token or {}
        deck.reference.collection("shares").document(user.uid).set({
            "email": email,
            "name": user.display_name or "",
            "sharedAt": firestore.SERVER_TIMESTAMP,
        })
        deck.reference.update({
            "sharedWith": firestore.ArrayUnion([user.uid]),
            "sharedBy": who.get("name") or account.get("displayName") or who.get("email", ""),
        })
    return {"added": new, "shares": _deck_shares(deck)}


@https_fn.on_call()
def list_deck_shares(req: https_fn.CallableRequest) -> dict:
    uid = _require_user(req)
    db = firestore.client()
    deck = _owned(db, "decks", (req.data or {}).get("deckId"), uid, "That deck no longer exists.")
    return {"shares": _deck_shares(deck)}


@https_fn.on_call(timeout_sec=60)
def unshare_deck(req: https_fn.CallableRequest) -> dict:
    """The owner stops sharing a deck with someone, or a recipient removes a shared deck from their decks.
    The recipient's practice sessions on it go too, since they can no longer open the deck."""
    uid = _require_user(req)
    db = firestore.client()
    data = req.data or {}
    deck_id = _clean(data.get("deckId"), 128)
    deck = db.collection("decks").document(deck_id).get() if deck_id else None
    recipient = _clean(data.get("uid"), 128) or uid
    if deck is None or not deck.exists or not sharing.can_unshare(uid, deck.get("ownerId"), recipient):
        raise _not_found("That deck no longer exists.")
    if recipient == deck.get("ownerId"):
        raise _invalid("Pick someone the deck is shared with.")
    writer = db.bulk_writer()
    for s in db.collection("sessions").where("ownerId", "==", recipient).where("deckId", "==", deck.id).stream():
        writer.delete(s.reference)
    writer.delete(deck.reference.collection("shares").document(recipient))
    writer.close()
    deck.reference.update({"sharedWith": firestore.ArrayRemove([recipient])})
    return {"ok": True, "shares": _deck_shares(deck) if uid == deck.get("ownerId") else []}


@https_fn.on_request(timeout_sec=30)
def site_stats(req: https_fn.Request) -> https_fn.Response:
    """/api/stats: {decks, answers}, the AI decks built and the questions in them (every one checked before it was saved).
    Shared copies aren't counted again. Cached for an hour, so a busy landing page costs a few reads an hour."""
    decks = answers = 0
    try:
        query = firestore.client().collection("decks").where("source", "==", "ai")
        result = query.count(alias="decks").sum("questionCount", alias="answers").get()[0]
        by = {r.alias: r.value for r in result}
        decks, answers = int(by.get("decks") or 0), int(by.get("answers") or 0)
    except Exception:  # the page just doesn't show a count
        log.exception("site_stats failed")
    return https_fn.Response(json.dumps({"decks": decks, "answers": answers}), mimetype="application/json",
                             headers={"Cache-Control": "public, max-age=600, s-maxage=3600"})


# The Instagram Reel for tutors, made on demand from the admin's home page (reels.py writes it, reel_video.py animates it). Admin only, except the video link,
# which works for anyone who has its unguessable address, like a question post's card.
REEL_TIMEZONE = "America/New_York"


def _reels(db):
    return db.collection("dailyReels")


def _reel_day() -> str:
    return datetime.now(ZoneInfo(REEL_TIMEZONE)).date().isoformat()


def _reel_row(doc) -> dict:
    import reels

    r = doc.to_dict()
    script = r.get("script") or {}
    ready = r.get("status") == "ready"
    return {
        "token": doc.id,
        "day": r.get("day", ""),
        "theme": r.get("theme", ""),
        "kind": r.get("kind", ""),
        "status": r.get("status", ""),
        "error": r.get("error", ""),
        "hook": script.get("hook", ""),
        "caption": reels.full_caption(script) if ready else "",
        "bytes": r.get("bytes", 0),
        "seconds": r.get("seconds", 0),
        "createdAt": _ms(r.get("createdAt")),
    }


def _make_reel(db, kind: str) -> dict:
    """Writes, animates and saves one Reel for today. The video is kept in parts under the Reel (see reels.CHUNK_BYTES)."""
    import reel_video
    import reels

    today = date.fromisoformat(_reel_day())
    made_today = _count(_reels(db).where("day", "==", today.isoformat()))
    theme = reels.theme_for(today, made_today)
    recent = _reels(db).order_by("createdAt", direction=firestore.Query.DESCENDING).limit(14).stream()
    hooks = [(d.to_dict().get("script") or {}).get("hook", "") for d in recent]
    ref = _reels(db).document(reels.new_token())
    ref.set({"day": today.isoformat(), "theme": theme["key"], "kind": kind, "status": "making", "createdAt": firestore.SERVER_TIMESTAMP})
    try:
        script = reels.write_script(theme, hooks)
        video = reel_video.render(script, reels.palette_for(today, made_today, len(reel_video.PALETTES)))
        parts = reels.chunks(video)
        for i, part in enumerate(parts):  # one write each: a batch of them could pass Firestore's request size limit
            ref.collection("parts").document(f"{i:03d}").set({"data": part})
        ref.update({"status": "ready", "script": script, "bytes": len(video), "parts": len(parts), "seconds": reel_video.DURATION})
    except Exception as e:
        log.exception("couldn't make the %s Reel", kind)
        ref.update({"status": "failed", "error": str(e)[:300]})
        raise
    finally:
        _record_spend(db)
    _prune_reels(db)
    return _reel_row(ref.get())


def _prune_reels(db) -> None:
    import reels

    old = _reels(db).order_by("createdAt", direction=firestore.Query.DESCENDING).offset(reels.KEEP_REELS).stream()
    for doc in old:
        db.recursive_delete(doc.reference)


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=540, memory=options.MemoryOption.GB_2, cpu=2)
def admin_make_reel(req: https_fn.CallableRequest) -> dict:
    """Admin only: a new Reel, made only when the admin asks (there's no daily schedule). A second one the same day gets the next theme."""
    from generator import GenerationError

    _require_admin(req)
    try:
        return _make_reel(firestore.client(), "extra")
    except GenerationError as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, f"{e} ({e.detail})" if e.detail else str(e))
    except Exception as e:
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.INTERNAL, f"The Reel couldn't be made. Try again. ({type(e).__name__}: {e})")


@https_fn.on_call()
def admin_list_reels(req: https_fn.CallableRequest) -> dict:
    """Admin only: the latest Reels, newest first."""
    _require_admin(req)
    docs = _reels(firestore.client()).order_by("createdAt", direction=firestore.Query.DESCENDING).limit(14).stream()
    return {"reels": [_reel_row(d) for d in docs], "today": _reel_day()}


@https_fn.on_request(memory=options.MemoryOption.MB_512, timeout_sec=60)
def reel_file(req: https_fn.Request) -> https_fn.Response:
    """/reel/TOKEN.mp4: a Reel's video, with range requests (Safari and iPhones need them). ?download=1 saves it."""
    import reels

    parts = [p for p in req.path.split("/") if p]
    rest = parts[parts.index("reel") + 1:] if "reel" in parts else []  # the emulator's URL has the function's name first
    token = _clean(rest[0], 80).removesuffix(".mp4") if rest else ""
    ref = _reels(firestore.client()).document(token) if token else None
    snap = ref.get() if ref is not None else None
    if snap is None or not snap.exists or snap.get("status") != "ready":
        return https_fn.Response("Not found", status=404)
    data = b"".join(p.get("data") for p in ref.collection("parts").stream())  # parts come back in name order
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=86400"}
    if req.args.get("download"):
        headers["Content-Disposition"] = f'attachment; filename="mathsprint-reel-{snap.get("day")}-{snap.get("theme")}.mp4"'
    try:
        span = reels.byte_range(req.headers.get("Range"), len(data))
    except ValueError:
        return https_fn.Response(status=416, headers={"Content-Range": f"bytes */{len(data)}"})
    if span is None:
        return https_fn.Response(data, mimetype="video/mp4", headers=headers)
    first, last = span
    headers["Content-Range"] = f"bytes {first}-{last}/{len(data)}"
    return https_fn.Response(data[first:last + 1], status=206, mimetype="video/mp4", headers=headers)


# --- SAT and PSAT mock tests (mock_exams.py) ----------------------------------------------------------------------
# mockTests/{id} (+questions) is a test the admin built, module by module. mockLinks/{token} is a public link to one,
# and mockAttempts/{token} one person's try. All three are read and written only here (firestore.rules).

# A module being built for longer than this has failed (its function timed out), so it can be built again.
MOCK_BUILD_STALE_MS = 35 * 60 * 1000
MAX_MOCK_ATTEMPTS = 20000


def _mock_test(db, test_id: object):
    test_id = _clean(test_id, 64)
    snap = db.collection("mockTests").document(test_id).get() if test_id else None
    if snap is None or not snap.exists:
        raise _not_found("That test no longer exists.")
    return snap


def _mock_ready(t: dict) -> bool:
    mods = t.get("modules") or {}
    return all((mods.get(k) or {}).get("status") == "ready" for k in mock_exams.MODULES)


def _mock_questions(test_ref, key: str) -> list[dict]:
    docs = [d.to_dict() for d in test_ref.collection("questions").where("module", "==", key).stream()]
    return sorted(docs, key=lambda q: q.get("order", 0))


def _mock_link_row(db, doc) -> dict:
    l = doc.to_dict()
    attempts = db.collection("mockAttempts").where("link", "==", doc.id)
    return {
        "token": doc.id,
        "label": l.get("label", ""),
        "listed": bool(l.get("listed")),
        "closed": bool(l.get("closed")),
        "createdAt": _ms(l.get("createdAt")),
        "plays": _count(attempts),
        "finished": _count(attempts.where("stage", "==", "done")),
    }


def _mock_row(db, doc, links: list | None = None) -> dict:
    t = doc.to_dict()
    now = _now_ms()
    modules = {}
    for k in mock_exams.MODULES:
        m = dict((t.get("modules") or {}).get(k) or {"status": "empty"})
        if m.get("status") == "building" and now - int(m.get("startedAtMs") or 0) > MOCK_BUILD_STALE_MS:
            m = {**m, "status": "failed", "error": "The build stopped before it finished. Build it again."}
        modules[k] = {**{f: m.get(f) for f in ("status", "count", "dropped", "error")}, "target": mock_exams.module_count(k)}
    if links is None:
        links = list(db.collection("mockLinks").where("testId", "==", doc.id).stream())
    return {
        "id": doc.id,
        "exam": t.get("exam"),
        "examName": mock_exams.EXAMS[t.get("exam", "sat")]["fullName"],
        "title": t.get("title", ""),
        "createdAt": _ms(t.get("createdAt")),
        "modules": modules,
        "ready": _mock_ready(t),
        "attempts": _count(db.collection("mockAttempts").where("testId", "==", doc.id)),
        "links": sorted((_mock_link_row(db, l) for l in links), key=lambda r: -(r["createdAt"] or 0)),
    }


@https_fn.on_call(timeout_sec=120)
def admin_list_mocks(req: https_fn.CallableRequest) -> dict:
    _require_admin(req)
    db = firestore.client()
    links: dict[str, list] = {}
    for l in db.collection("mockLinks").stream():
        links.setdefault(l.get("testId"), []).append(l)
    rows = [_mock_row(db, d, links.get(d.id, [])) for d in db.collection("mockTests").stream()]
    return {"tests": sorted(rows, key=lambda r: -(r["createdAt"] or 0)), "exams": [mock_exams.layout(e) for e in mock_exams.EXAMS]}


@https_fn.on_call()
def admin_create_mock(req: https_fn.CallableRequest) -> dict:
    uid = _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    exam = data.get("exam")
    if not mock_exams.is_exam(exam):
        raise _invalid("Pick the SAT or the PSAT.")
    title = _clean(data.get("title"), 80) or f"{mock_exams.EXAMS[exam]['name']} Practice Test"
    ref = db.collection("mockTests").document()
    ref.set({
        "ownerUid": uid,
        "exam": exam,
        "title": title,
        "modules": {k: {"status": "empty"} for k in mock_exams.MODULES},
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _mock_row(db, ref.get(), [])


@https_fn.on_call(secrets=["ANTHROPIC_API_KEY"], timeout_sec=1800, memory=options.MemoryOption.GB_1)
def admin_build_mock_module(req: https_fn.CallableRequest) -> dict:
    """Admin only: Claude writes one module of a mock test (replacing what it had). Refused once anyone has taken the
    test, since their results point at its questions."""
    from generator import GenerationError
    from mock_exams_writer import write_module

    _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    test = _mock_test(db, data.get("testId"))
    key = data.get("module")
    if key not in mock_exams.MODULES:
        raise _invalid("That module isn't part of the test.")
    if _count(db.collection("mockAttempts").where("testId", "==", test.id)) > 0:
        raise _denied("People have already taken this test, so its questions can't change. Make a new test instead.")
    ref = test.reference
    now = _now_ms()

    @firestore.transactional
    def claim(transaction) -> bool:
        m = ((_txn_data(transaction, ref).get("modules") or {}).get(key)) or {}
        if m.get("status") == "building" and now - int(m.get("startedAtMs") or 0) < MOCK_BUILD_STALE_MS:
            return False
        transaction.update(ref, {f"modules.{key}": {"status": "building", "startedAtMs": now}})
        return True

    if not claim(db.transaction()):
        raise _denied("This module is already being built.")
    try:
        result = write_module(test.get("exam"), key)
        writer = db.bulk_writer()
        for old in ref.collection("questions").where("module", "==", key).stream():
            writer.delete(old.reference)
        writer.close()
        writer = db.bulk_writer()
        for i, q in enumerate(result.questions):
            writer.set(ref.collection("questions").document(f"{key}-{i:02d}"), {**q, "order": i})
        writer.close()
        ref.update({f"modules.{key}": {"status": "ready", "count": len(result.questions), "dropped": result.dropped, "builtAtMs": _now_ms()}})
    except Exception as e:
        if isinstance(e, GenerationError):
            message = f"{e} ({e.detail})" if e.detail else str(e)
        else:
            log.exception("mock module %s of %s failed", key, test.id)
            message = f"The module couldn't be built. Try again. ({type(e).__name__}: {e})"
        ref.update({f"modules.{key}": {"status": "failed", "error": message[:500]}})
        raise https_fn.HttpsError(https_fn.FunctionsErrorCode.FAILED_PRECONDITION, message)
    finally:
        _record_spend(db)
    return _mock_row(db, ref.get())


@https_fn.on_call(timeout_sec=60)
def admin_get_mock(req: https_fn.CallableRequest) -> dict:
    """Admin only: a test with every question and answer, to look over before sharing it."""
    _require_admin(req)
    db = firestore.client()
    test = _mock_test(db, (req.data or {}).get("testId"))
    return {
        **_mock_row(db, test),
        "questions": {k: _mock_questions(test.reference, k) for k in mock_exams.MODULES},
    }


@https_fn.on_call(timeout_sec=300)
def admin_delete_mock(req: https_fn.CallableRequest) -> dict:
    """Admin only: deletes a test with its links and everyone's results on it."""
    _require_admin(req)
    db = firestore.client()
    test = _mock_test(db, (req.data or {}).get("testId"))
    writer = db.bulk_writer()
    for coll in ("mockAttempts", "mockLinks"):
        for d in db.collection(coll).where("testId", "==", test.id).stream():
            writer.delete(d.reference)
    writer.close()
    db.recursive_delete(test.reference)
    return {"ok": True}


@https_fn.on_call()
def admin_create_mock_link(req: https_fn.CallableRequest) -> dict:
    uid = _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    test = _mock_test(db, data.get("testId"))
    if not _mock_ready(test.to_dict()):
        raise _denied("Build every module of this test before making a link.")
    ref = db.collection("mockLinks").document(leaderboards.new_token())
    ref.set({
        "testId": test.id,
        "ownerUid": uid,
        "label": _clean(data.get("label"), 80),
        # Listed links show on every student's SAT & PSAT page, as well as working for anyone with the link.
        "listed": bool(data.get("listed", True)),
        "closed": False,
        "createdAt": firestore.SERVER_TIMESTAMP,
    })
    return _mock_row(db, test)


@https_fn.on_call()
def admin_update_mock_link(req: https_fn.CallableRequest) -> dict:
    """Admin only: list or unlist a link on students' pages, or close it to new tries (results stay viewable)."""
    _require_admin(req)
    db = firestore.client()
    data = req.data or {}
    token = _clean(data.get("token"), 64)
    snap = db.collection("mockLinks").document(token).get() if token else None
    if snap is None or not snap.exists:
        raise _not_found("That link no longer exists.")
    changes = {k: bool(data[k]) for k in ("listed", "closed") if k in data}
    if changes:
        snap.reference.update(changes)
    return _mock_row(db, _mock_test(db, snap.get("testId")))


def _mock_link(db, token: object):
    token = _clean(token, 64)
    link = db.collection("mockLinks").document(token).get() if token else None
    if link is None or not link.exists:
        raise _not_found("This test link doesn't work anymore.")
    test = db.collection("mockTests").document(link.get("testId")).get()
    if not test.exists:
        raise _not_found("This test link doesn't work anymore.")
    return link, test


def _mock_attempt(db, link, attempt_token: object):
    attempt_token = _clean(attempt_token, 64)
    snap = db.collection("mockAttempts").document(attempt_token).get() if attempt_token else None
    if snap is None or not snap.exists or snap.get("link") != link.id:
        return None
    return snap


def _mock_meta(link, test) -> dict:
    t = test.to_dict()
    return {
        "token": link.id,
        "title": t.get("title", ""),
        "closed": bool(link.get("closed")),
        "ready": _mock_ready(t),
        **mock_exams.layout(t.get("exam", "sat")),
    }


def _public_mock_question(q: dict) -> dict:
    return {
        "passage": q.get("passage", ""),
        "prompt": q.get("prompt", ""),
        "math": q.get("math", ""),
        "figure": q.get("figure"),
        "type": q.get("type", "choice"),
        "choices": q.get("choices") or [],
        "pair": bool(q.get("pair")),
    }


def _mock_result(test, a: dict, viewer: str | None) -> dict:
    """The score anyone sees, plus (for the account the result is saved to) strong and weak areas and every question
    with its answer and explanation."""
    exam = test.get("exam")
    lo, hi = mock_exams.EXAMS[exam]["section"]
    mods = a.get("modules") or {}
    mine = bool(viewer) and a.get("uid") == viewer
    out = {
        "scores": a.get("scores"),
        "sectionRange": [lo, hi],
        "totalRange": [2 * lo, 2 * hi],
        "route": a.get("route") or {},
        "modules": [{
            "stage": s,
            "section": mock_exams.STAGE_SECTION[s],
            "level": mock_exams.MODULES.get((mods.get(s) or {}).get("key", ""), {}).get("level", ""),
            "right": (mods.get(s) or {}).get("right", 0),
            "total": (mods.get(s) or {}).get("total", 0),
        } for s in mock_exams.STAGES],
        "completedAt": a.get("completedAtMs"),
        "saved": bool(a.get("uid")),
        "mine": mine,
    }
    if mine:
        rows = [r for s in mock_exams.STAGES for r in (mods.get(s) or {}).get("rows") or []]
        out["analysis"] = mock_exams.analysis(rows)
        review = []
        for s in mock_exams.STAGES:
            m = mods.get(s) or {}
            answers, results = m.get("answers") or {}, m.get("results") or {}
            for i, q in enumerate(_mock_questions(test.reference, m.get("key", ""))):
                review.append({
                    **_public_mock_question(q),
                    "stage": s,
                    "number": i + 1,
                    "domain": q.get("domain", ""),
                    "skill": q.get("skill", ""),
                    "difficulty": q.get("difficulty", ""),
                    "answer": answers.get(str(i), ""),
                    "correct": bool(results.get(str(i))),
                    "answerDisplay": q.get("answerDisplay", ""),
                    "steps": q.get("steps") or [],
                })
        out["review"] = review
    return out


def _mock_state(db, link, test, attempt_id: str, a: dict, viewer: str | None, begin: bool = False) -> dict:
    meta = _mock_meta(link, test)
    stage = a.get("stage", "rw1")
    base = {**meta, "attempt": attempt_id, "stage": stage, "saved": bool(a.get("uid"))}
    if stage == "done":
        return {**base, "result": _mock_result(test, a, viewer)}
    route = a.get("route") or {}
    key = mock_exams.module_for(stage, route)
    mod = (a.get("modules") or {}).get(stage) or {}
    now = _now_ms()
    started = int(mod.get("startedAtMs") or 0)
    if begin and not started:
        started = now
        db.collection("mockAttempts").document(attempt_id).update({f"modules.{stage}": {"key": key, "startedAtMs": now}})
    section = mock_exams.STAGE_SECTION[stage]
    info = {
        "section": section,
        "sectionName": mock_exams.SECTIONS[section]["name"],
        "number": 1 if stage in ("rw1", "m1") else 2,
        "questions": mock_exams.module_count(key),
        "minutes": mock_exams.SECTIONS[section]["minutes"],
    }
    if not started:
        # Between modules: the intro screen, and before Math the 10-minute break.
        return {**base, "module": info, "started": False, "breakFromMs": a.get("breakFromMs") if stage == "m1" else None, "now": now}
    limit = mock_exams.module_seconds(stage)
    questions = _mock_questions(test.reference, key)
    return {
        **base,
        "module": {**info, "questions": len(questions)},
        "started": True,
        "remainingSec": max(0.0, limit - (now - started) / 1000),
        "questions": [_public_mock_question(q) for q in questions],
    }


@https_fn.on_call()
def open_mock(req: https_fn.CallableRequest) -> dict:
    """No sign-in. With just the link: what the test is. With start: a new try (saved to the account if signed in).
    With an attempt: where that try is (begin starts the module's clock), or its result."""
    db = firestore.client()
    data = req.data or {}
    link, test = _mock_link(db, data.get("token"))
    viewer = req.auth.uid if req.auth else None
    attempt = _mock_attempt(db, link, data.get("attempt"))
    if attempt is None and not data.get("start"):
        return _mock_meta(link, test)
    if attempt is None:
        if link.get("closed") or not _mock_ready(test.to_dict()):
            raise _denied("This test isn't taking new tries right now.")
        if _count(db.collection("mockAttempts").where("testId", "==", test.id)) >= MAX_MOCK_ATTEMPTS:
            raise _denied("This test has been taken as many times as it can be.")
        ref = db.collection("mockAttempts").document(leaderboards.new_token())
        a = {
            "testId": test.id,
            "link": link.id,
            "exam": test.get("exam"),
            "title": test.get("title"),
            "stage": "rw1",
            "route": {},
            "modules": {},
            **({"uid": viewer} if viewer else {}),
            "startedAtMs": _now_ms(),
            "createdAt": firestore.SERVER_TIMESTAMP,
        }
        ref.set(a)
        return _mock_state(db, link, test, ref.id, a, viewer)
    return _mock_state(db, link, test, attempt.id, attempt.to_dict(), viewer, bool(data.get("begin")))


@https_fn.on_call()
def submit_mock_module(req: https_fn.CallableRequest) -> dict:
    """Grades the module the attempt is on and moves to the next one: after module 1 of a section, its result picks the
    easier or harder module 2; after the last module, the scores."""
    db = firestore.client()
    data = req.data or {}
    link, test = _mock_link(db, data.get("token"))
    attempt = _mock_attempt(db, link, data.get("attempt"))
    if attempt is None:
        raise _not_found("This try no longer exists. Open the test link again.")
    viewer = req.auth.uid if req.auth else None
    ref = attempt.reference
    stage = data.get("stage")

    @firestore.transactional
    def run(transaction) -> dict:
        a = _txn_data(transaction, ref)
        if a.get("stage") != stage or stage not in mock_exams.STAGES:
            return a  # a retry or a second tab: the module was already handed in
        route = dict(a.get("route") or {})
        mod = (a.get("modules") or {}).get(stage) or {}
        if not mod.get("startedAtMs"):
            raise _invalid("This module hasn't started yet.")
        key = mod.get("key") or mock_exams.module_for(stage, route)
        questions = _mock_questions(test.reference, key)
        now = _now_ms()
        used = (now - int(mod["startedAtMs"])) / 1000
        limit = mock_exams.module_seconds(stage)
        answers = groups.clean_answers(data.get("answers"), len(questions))
        graded = groups.grade(questions, answers)
        section = mock_exams.STAGE_SECTION[stage]
        rows = [{
            "section": section,
            "domain": q.get("domain", ""),
            "skill": q.get("skill", ""),
            "difficulty": q.get("difficulty", ""),
            "correct": bool(graded["results"].get(str(i))),
        } for i, q in enumerate(questions)]
        changes = {f"modules.{stage}": {
            **mod,
            "key": key,
            "answers": answers,
            "results": graded["results"],
            "right": graded["score"],
            "total": len(questions),
            "rows": rows,
            "usedSec": round(min(used, limit)),
            # Answers that came in well after the clock ran out (a tampered page) are flagged for the admin.
            **({"late": True} if used > limit + mock_exams.GRACE_SEC else {}),
            "times": groups.clean_times(data.get("times"), len(questions), min(used, limit)),
            "submittedAtMs": now,
        }}
        nxt = mock_exams.STAGES[mock_exams.STAGES.index(stage) + 1] if stage != "m2" else "done"
        if stage in ("rw1", "m1"):
            route[section] = mock_exams.route_after(graded["score"], len(questions))
            changes["route"] = route
        if stage == "rw2":
            changes["breakFromMs"] = now
        changes["stage"] = nxt
        if nxt == "done":
            mods = {**(a.get("modules") or {}), stage: changes[f"modules.{stage}"]}
            right = {s: (mods.get(s) or {}).get("right", 0) for s in mock_exams.STAGES}
            totals = {s: (mods.get(s) or {}).get("total", 0) for s in mock_exams.STAGES}
            changes["scores"] = mock_exams.scores(a.get("exam") or test.get("exam"), route, right, totals)
            changes["completedAtMs"] = now
        transaction.update(ref, changes)
        return None

    run(db.transaction())
    return _mock_state(db, link, test, attempt.id, ref.get().to_dict(), viewer)


@https_fn.on_call()
def claim_mock(req: https_fn.CallableRequest) -> dict:
    """Saves a try to the signed-in account: its score joins their progress, and they see strong and weak areas."""
    uid = _require_user(req)
    db = firestore.client()
    data = req.data or {}
    link, test = _mock_link(db, data.get("token"))
    attempt = _mock_attempt(db, link, data.get("attempt"))
    if attempt is None:
        raise _not_found("This try no longer exists.")
    owner = attempt.get("uid") if "uid" in attempt.to_dict() else None
    if owner and owner != uid:
        raise _denied("This result is saved to another account.")
    if not owner:
        attempt.reference.update({"uid": uid, "claimedAtMs": _now_ms()})
    return _mock_state(db, link, test, attempt.id, attempt.reference.get().to_dict(), uid)


@https_fn.on_call(timeout_sec=60)
def my_mock_tests(req: https_fn.CallableRequest) -> dict:
    """The signed-in student's SAT and PSAT tries (finished ones with scores, oldest first), strong and weak areas
    across every finished test, and the tests the admin listed for everyone."""
    uid = _require_user(req)
    db = firestore.client()
    done, going, rows = [], [], []
    for d in db.collection("mockAttempts").where("uid", "==", uid).stream():
        a = d.to_dict()
        row = {
            "attempt": d.id,
            "token": a.get("link"),
            "title": a.get("title", ""),
            "exam": a.get("exam", "sat"),
            "examName": mock_exams.EXAMS.get(a.get("exam", "sat"), mock_exams.EXAMS["sat"])["fullName"],
            "startedAt": a.get("startedAtMs"),
        }
        if a.get("stage") == "done":
            done.append({**row, "scores": a.get("scores"), "completedAt": a.get("completedAtMs"),
                         "sectionRange": list(mock_exams.EXAMS.get(row["exam"], mock_exams.EXAMS["sat"])["section"])})
            rows += [r for s in mock_exams.STAGES for r in ((a.get("modules") or {}).get(s) or {}).get("rows") or []]
        else:
            going.append({**row, "stage": a.get("stage")})
    available = []
    for l in db.collection("mockLinks").where("listed", "==", True).stream():
        if l.get("closed"):
            continue
        t = db.collection("mockTests").document(l.get("testId")).get()
        if not t.exists or not _mock_ready(t.to_dict()):
            continue
        available.append({"token": l.id, "title": t.get("title"), "exam": t.get("exam"),
                          "examName": mock_exams.EXAMS[t.get("exam")]["fullName"], "createdAt": _ms(l.get("createdAt"))})
    return {
        "finished": sorted(done, key=lambda r: r["completedAt"] or 0),
        "inProgress": sorted(going, key=lambda r: -(r["startedAt"] or 0)),
        "analysis": mock_exams.analysis(rows),
        "available": sorted(available, key=lambda r: -(r["createdAt"] or 0)),
        "layouts": {e: mock_exams.layout(e) for e in mock_exams.EXAMS},
    }
