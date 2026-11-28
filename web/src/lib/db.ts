import {
  deleteField,
  addDoc,
  arrayRemove,
  arrayUnion,
  collection,
  deleteDoc,
  doc,
  getDoc,
  getDocs,
  onSnapshot,
  orderBy,
  query,
  type QueryDocumentSnapshot,
  serverTimestamp,
  setDoc,
  Timestamp,
  updateDoc,
  where,
  writeBatch,
} from "firebase/firestore";
import { httpsCallable } from "firebase/functions";
import { db, functions } from "./firebase";
import type { AccountSummary, ClaudeCredit, DailyReel, Challenge, OpenChallenge, OpenPublicTest, OpenQuestionPost, PostAnswer, QuestionPost, PublicPlayer, PublicTest, PlayedChallenge, SentChallenge, AdminAccount, EngagementChannel, EngagementLink, EngagementUser, ScoreRule, Group, OfferCode, ProblemReport, PromotionOffer, PublicOfferCode, RedeemedOffer, SentOffer, GroupTest, Invite, OpenClassTest, OpenTest, TestResults, TestTaker, UpgradeRequest, ConceptStat, Deck, DeckShare, Difficulty, EndReason, Mode, PlanId, PlanLimits, PracticeSession, PublicDeckCard, Question, TeacherExam, TeacherExamsCatalog } from "./types";
import { isCorrect } from "./grading";
import { SAMPLE_DECK } from "./sampleDeck";
import type { SampleRow } from "./samplePlayers";
import { moveTo, opened, secondsOn } from "./timing";

const toDate = (v: unknown) => (v instanceof Timestamp ? v.toDate() : null);

/** The student's own decks, newest first, then the decks other people shared with them, then the admin's public
 * decks (less the ones this student hid, which come back as `hidden`). A deck that is both shared and public shows once. */
export async function listDecks(uid: string): Promise<{ decks: Deck[]; hidden: Deck[] }> {
  const toDeck = (d: QueryDocumentSnapshot) => ({ id: d.id, ...d.data(), createdAt: toDate(d.data().createdAt) }) as Deck;
  const newest = (a: Deck, b: Deck) => (b.createdAt?.getTime() ?? 0) - (a.createdAt?.getTime() ?? 0);
  const [own, shared, pub, hidden] = await Promise.all([
    getDocs(query(collection(db, "decks"), where("ownerId", "==", uid), orderBy("createdAt", "desc"))),
    getDocs(query(collection(db, "decks"), where("sharedWith", "array-contains", uid))),
    // Public decks are new: until the rules allowing them are deployed this read is refused, which shows none.
    getDocs(query(collection(db, "decks"), where("public", "==", true))).catch(() => null),
    hiddenDecks(uid),
  ]);
  const seen = new Set<string>();
  const once = (d: Deck) => !seen.has(d.id) && !!seen.add(d.id);
  // Teacher exam decks are public too, but they belong on the teacher exams page, not on everyone's home page.
  const publicDecks = pub?.docs.map(toDeck).filter((d) => d.ownerId !== uid && !d.certExam).sort(newest) ?? [];
  const decks = [
    ...own.docs.map(toDeck),
    ...shared.docs.map(toDeck).sort(newest),
    ...publicDecks.filter((d) => !hidden.includes(d.id)),
  ].filter(once);
  return { decks, hidden: publicDecks.filter((d) => hidden.includes(d.id) && !seen.has(d.id)) };
}

/** The public decks this student took off their home page. */
export async function hiddenDecks(uid: string): Promise<string[]> {
  try {
    const d = await getDoc(doc(db, "users", uid));
    const ids = d.exists() ? d.data().hiddenDecks : null;
    return Array.isArray(ids) ? ids.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

/** Takes a public deck off this student's home page. The admin's deck, and the student's practice history, stay. */
export function hidePublicDeck(uid: string, deckId: string) {
  return setDoc(doc(db, "users", uid), { hiddenDecks: arrayUnion(deckId) }, { merge: true });
}

/** Puts every public deck this student hid back on their home page. */
export function showHiddenDecks(uid: string, deckIds: string[]) {
  return setDoc(doc(db, "users", uid), { hiddenDecks: arrayRemove(...deckIds) }, { merge: true });
}

/** Admin only (the rules check): makes one of the admin's decks public to everyone, or private again. */
export function setDeckPublic(deckId: string, isPublic: boolean) {
  return updateDoc(doc(db, "decks", deckId), { public: isPublic });
}

/** Admin only (the rules check): puts one of the admin's decks on the teacher exams page for an exam, where every
 * teacher account can practice it, or takes it off. It isn't public, so students never see it. */
export function setDeckCertExam(deckId: string, exam: TeacherExam | null) {
  return updateDoc(
    doc(db, "decks", deckId),
    exam ? { certExam: exam.id, examPace: exam.minutesPerQuestion, public: false } : { certExam: deleteField(), examPace: deleteField() },
  );
}

/** The teacher certification exams page: exams, states and their decks. Teacher accounts and the admin only. */
export async function listTeacherExams(): Promise<TeacherExamsCatalog> {
  return (await httpsCallable<object, TeacherExamsCatalog>(functions, "list_teacher_exams")({})).data;
}

/** Says whether this account's owner is a teacher, which turns teacher tools on or off. */
export async function setTeacher(isTeacher: boolean) {
  return (await httpsCallable<{ isTeacher: boolean }, { isTeacher: boolean }>(functions, "set_teacher")({ isTeacher })).data;
}

/** The public decks as the sign-in page lists them. Works signed out. */
export async function listPublicDeckCards(): Promise<PublicDeckCard[]> {
  return (await httpsCallable<object, { decks: PublicDeckCard[] }>(functions, "list_public_decks")({})).data.decks;
}

export async function getDeck(deckId: string): Promise<Deck | null> {
  const d = await getDoc(doc(db, "decks", deckId));
  return d.exists() ? ({ id: d.id, ...d.data(), createdAt: toDate(d.data().createdAt) } as Deck) : null;
}

export async function getQuestions(deckId: string): Promise<Question[]> {
  const snap = await getDocs(query(collection(db, "decks", deckId, "questions"), orderBy("order")));
  return snap.docs.map((d) => ({ id: d.id, ...d.data() }) as Question);
}

export interface GenerateInput {
  topic: string;
  count: number;
  difficulty: Difficulty;
  level: string;
  notes: string;
  subject: string;
  accessCode: string;
  /** A PDF to write the deck from, base64-encoded; `topic` is then an optional focus. */
  pdf?: string;
  pdfName?: string;
  /** Every question multiple choice, so nobody types an answer. */
  choicesOnly?: boolean;
  /** Where the server reports how far it has got; see `watchDeckProgress`. */
  progressId?: string;
  /** Admin only: a teacher certification exam deck, all of the exam (focus null) or one content category by index. */
  certExam?: string;
  certFocus?: number | null;
}

/** How far a deck being built has got. `written` counts questions Claude has finished writing, `checked` those
 * whose answers passed the check, `fixing` those being rewritten because they didn't. It ends as "done" with the
 * new deck's id, or "failed" with the error. */
export interface DeckProgress {
  total: number;
  written: number;
  checked: number;
  fixing?: number;
  stage: "reading" | "writing" | "checking" | "fixing" | "saving" | "done" | "failed";
  deckId?: string;
  dropped?: number;
  /** Adding questions to a deck: how many were added. */
  added?: number;
  error?: string;
}

export const newProgressId = () => doc(collection(db, "deckProgress")).id;

/** Calls back with each update the server makes while building the deck; returns the function that stops watching. */
/** Deletes the progress record once the app has read how the build ended. */
export function clearDeckProgress(id: string) {
  deleteDoc(doc(db, "deckProgress", id)).catch(() => {});
}

export function watchDeckProgress(id: string, onChange: (p: DeckProgress | null) => void) {
  return onSnapshot(
    doc(db, "deckProgress", id),
    (snap) => onChange(snap.exists() ? (snap.data() as DeckProgress) : null),
    // The bar is a nicety: if it can't be watched, the build carries on and the page just shows it running.
    () => onChange(null),
  );
}

export async function generateDeck(input: GenerateInput) {
  const call = httpsCallable<GenerateInput, { deckId: string; questionCount: number; dropped: number }>(
    functions,
    "generate_deck",
    // Pro Max decks of 200 questions are written in parts and can take several minutes.
    { timeout: 1_800_000 },
  );
  return (await call(input)).data;
}

/** The owner's edit to one question. It's saved only if the server confirms the answer; a rejection says why. */
export interface QuestionEdit {
  deckId: string;
  questionId: string;
  prompt: string;
  math: string;
  steps: Question["steps"];
  concept: string;
  difficulty: Question["difficulty"];
  /** Numeric questions: the answer as students should see it, e.g. "x = 2, 3". */
  answer?: string;
  /** Numeric questions: other ways of writing the answer that also count as right. */
  acceptedAnswers?: string[];
  choices?: string[];
  answerChoice?: string;
  /** What to do with the question's picture; left out, it stays as it is. */
  picture?: PictureEdit;
}

/** redraw: Claude draws a new graph or diagram for the edited question (math decks), following `note` if given.
 * upload: the owner's own picture (`image`, a data URL from shrinkPicture) with a one-line description (`alt`).
 * remove: the question becomes text only. */
export type PictureEdit =
  | { action: "keep" }
  | { action: "redraw"; note: string }
  | { action: "upload"; image: string; alt: string }
  | { action: "remove" };

export async function editQuestion(edit: QuestionEdit) {
  // A redrawn picture takes a second Claude call before the answer check.
  const call = httpsCallable<QuestionEdit, { question: Partial<Question>; checked: boolean }>(functions, "edit_question", { timeout: 300_000 });
  return (await call(edit)).data.question;
}

/** A question the owner adds to their deck. Like an edit, it's saved only if the server confirms the answer. */
export type NewQuestion = Omit<QuestionEdit, "questionId"> & { type: Question["type"] };

export async function addQuestion(q: NewQuestion) {
  const call = httpsCallable<NewQuestion, { question: Question }>(functions, "add_question", { timeout: 300_000 });
  return (await call(q)).data.question;
}

/** Claude writes `count` more questions for the owner's deck, with the settings the deck was made with, checked like a
 * new deck's. Progress goes to the same record a deck build uses (see `watchDeckProgress`); it ends with `added`. */
export async function addAiQuestions(input: { deckId: string; count: number; progressId: string; pdf?: string }) {
  const call = httpsCallable<typeof input, { deckId: string; added: number; dropped: number; questionCount: number }>(
    functions,
    "add_ai_questions",
    { timeout: 1_800_000 },
  );
  return (await call(input)).data;
}

export async function deleteQuestion(deckId: string, questionId: string) {
  await httpsCallable<{ deckId: string; questionId: string }, { questionCount: number }>(functions, "delete_question")({ deckId, questionId });
}

export async function explainStep(args: { deckId: string; questionId: string; step: number | null; style: string }) {
  const call = httpsCallable<typeof args, { explanation: string }>(functions, "explain_step");
  return (await call(args)).data.explanation;
}

/** `invite` is the token from an invite link, so a brand new account credits the friend who invited it. `terms` is the
 * Terms of Use version the person agreed to on the sign-up form. */
export async function getAccount(invite?: string, ref?: string, terms?: string) {
  const data = { ...(invite ? { invite } : {}), ...(ref ? { ref } : {}), ...(terms ? { terms } : {}) };
  return (await httpsCallable<{ invite?: string; ref?: string; terms?: string }, AccountSummary>(functions, "get_account")(data)).data;
}

export async function acceptTerms(version: string) {
  await httpsCallable<{ version: string }, { ok: boolean }>(functions, "accept_terms")({ version });
}

/** No sign-in needed: whether an offer code can be redeemed. Throws with the reason (such as "expired on …") if not. */
export async function checkOfferCode(code: string) {
  return (await httpsCallable<{ code: string }, PublicOfferCode>(functions, "check_offer_code")({ code })).data;
}

export async function redeemOfferCode(code: string) {
  return (await httpsCallable<{ code: string }, RedeemedOffer>(functions, "redeem_offer_code")({ code })).data;
}

export async function adminCreateOfferCode(args: { plan: PlanId; months: number; redeemBy: string; maxUses: number | null; code: string; note: string }) {
  return (await httpsCallable<typeof args, OfferCode>(functions, "admin_create_offer_code")(args)).data;
}

export async function adminListOfferCodes() {
  return (await httpsCallable<void, { codes: OfferCode[] }>(functions, "admin_list_offer_codes")()).data.codes;
}

/** Turns a code off or on, or deletes it if nobody has redeemed it. */
export async function adminSetOfferCode(args: { code: string; active?: boolean; delete?: boolean }) {
  return (await httpsCallable<typeof args, OfferCode | { deleted: true }>(functions, "admin_set_offer_code")(args)).data;
}

/** Sends a code to people by email address; each sees it on their home page when they sign in (or sign up). */
export async function adminSendOfferCode(args: { code: string; emails: string; note: string }) {
  return (await httpsCallable<typeof args, SentOffer>(functions, "admin_send_offer_code")(args)).data;
}

export async function dismissOfferSend(id: string) {
  await httpsCallable<{ id: string }, { ok: boolean }>(functions, "dismiss_offer_send")({ id });
}

export async function createInvite(email: string) {
  return (await httpsCallable<{ email: string }, Invite>(functions, "create_invite")({ email })).data;
}

export async function listInvites() {
  return (await httpsCallable<void, { invites: Invite[] }>(functions, "list_invites")()).data.invites;
}

export async function listGroups() {
  return (await httpsCallable<void, { groups: Group[] }>(functions, "list_groups")()).data.groups;
}

/** Creates a group (no id) or replaces a group's name and emails. */
export async function saveGroup(group: { id?: string; name: string; emails: string[] }) {
  return (await httpsCallable<typeof group, Group>(functions, "save_group")(group)).data;
}

export async function deleteGroup(id: string) {
  await httpsCallable<{ id: string }, { ok: boolean }>(functions, "delete_group")({ id });
}

/** Gives every member of the group their own link and code. Assigning again adds anyone new to the group. */
export async function assignTest(args: { deckId: string; groupId: string; timeLimitSec: number; choicesOnly?: boolean }) {
  return (await httpsCallable<typeof args, { id: string; added: number; leftOut?: number }>(functions, "assign_test", { timeout: 120_000 })(args)).data;
}

export async function createClassTest(args: { deckId: string; name: string; domain: string; timeLimitSec: number; choicesOnly?: boolean }) {
  return (await httpsCallable<typeof args, { id: string; leftOut?: number }>(functions, "create_class_test", { timeout: 120_000 })(args)).data;
}

export async function setClassTestOpen(id: string, open: boolean) {
  return (await httpsCallable<{ id: string; open: boolean }, GroupTest>(functions, "set_class_test_open")({ id, open })).data;
}

export async function openClassTest(token: string, start = false) {
  return (await httpsCallable<{ token: string; start: boolean }, OpenClassTest>(functions, "open_class_test")({ token, start })).data;
}

export async function submitClassTest(token: string, answers: Record<string, string>, track: { times: number[]; visits: number[]; changes: number[] }) {
  return (await httpsCallable<object, OpenClassTest>(functions, "submit_class_test")({ token, answers, ...track })).data;
}

export async function listTests(deckId?: string) {
  return (await httpsCallable<{ deckId?: string }, { tests: GroupTest[] }>(functions, "list_tests")(deckId ? { deckId } : {})).data.tests;
}

export async function getTestResults(id: string) {
  return (await httpsCallable<{ id: string }, TestResults>(functions, "get_test_results")({ id })).data;
}

export async function resetTestLink(token: string) {
  return (await httpsCallable<{ token: string }, TestTaker>(functions, "reset_test_link")({ token })).data;
}

export async function deleteTest(id: string) {
  await httpsCallable<{ id: string }, { ok: boolean }>(functions, "delete_test", { timeout: 120_000 })({ id });
}

/** Group members don't sign in. Without a code this only says what the test is; with the right code it starts the clock. */
export async function openTest(token: string, code?: string) {
  return (await httpsCallable<{ token: string; code?: string }, OpenTest>(functions, "open_test")(code === undefined ? { token } : { token, code })).data;
}

export async function submitTest(token: string, code: string, answers: Record<string, string>, track: { times: number[]; visits: number[]; changes: number[] }) {
  return (await httpsCallable<object, OpenTest>(functions, "submit_test")({ token, code, answers, ...track })).data;
}

export async function createChallenge(sessionId: string) {
  return (await httpsCallable<{ sessionId: string }, Challenge>(functions, "create_challenge", { timeout: 60_000 })({ sessionId })).data;
}

/** No sign-in. Just the token: the score to beat. With start or an attempt: the questions, or the finished result. */
export async function openChallenge(args: { token: string; attempt?: string; start?: boolean; name?: string }) {
  return (await httpsCallable<typeof args, OpenChallenge>(functions, "open_challenge")(args)).data;
}

export async function submitChallenge(token: string, attempt: string, answers: Record<string, string>, times: number[]) {
  return (await httpsCallable<object, OpenChallenge>(functions, "submit_challenge")({ token, attempt, answers, times })).data;
}

export async function claimChallenge(token: string, attempt: string) {
  return (await httpsCallable<{ token: string; attempt: string }, { saved: boolean }>(functions, "claim_challenge")({ token, attempt })).data;
}

export async function listChallenges() {
  return (await httpsCallable<void, { sent: SentChallenge[]; played: PlayedChallenge[] }>(functions, "list_challenges")()).data;
}

/** Admin only: a public link to one of the admin's decks, which anyone can play from without an account. */
/** `samples` are the admin's own sample players; without them, `fill` asks for made-up ones. */
export async function createPublicTest(deckId: string, timeLimitSec: number, fill: boolean, samples?: SampleRow[], choicesOnly = false) {
  return (await httpsCallable<object, PublicTest>(functions, "create_public_test", { timeout: 120_000 })({ deckId, timeLimitSec, fill, samples, choicesOnly })).data;
}

/** Admin only: the admin's own sample players on a link's leaderboard, new made-up ones (fill), or none. */
export async function setPublicSamples(token: string, fill: boolean, samples?: SampleRow[]) {
  return (await httpsCallable<object, PublicTest>(functions, "set_public_samples")({ token, fill, samples })).data;
}

export async function listPublicTests(deckId?: string) {
  return (await httpsCallable<object, { tests: PublicTest[] }>(functions, "list_public_tests")(deckId ? { deckId } : {})).data.tests;
}

export async function publicTestPlayers(token: string) {
  return (await httpsCallable<object, { players: PublicPlayer[] }>(functions, "public_test_players")({ token })).data.players;
}

export async function removePublicPlayer(token: string, attempt: string) {
  await httpsCallable(functions, "remove_public_player")({ token, attempt });
}

export async function deletePublicTest(token: string) {
  await httpsCallable(functions, "delete_public_test", { timeout: 120_000 })({ token });
}

/** No sign-in. Just the token: the test and its leaderboard. With start and a name, or an attempt: the questions or the result. */
export async function openPublicTest(args: { token: string; attempt?: string; start?: boolean; name?: string }) {
  return (await httpsCallable<typeof args, OpenPublicTest>(functions, "open_public_test")(args)).data;
}

export async function submitPublicTest(token: string, attempt: string, answers: Record<string, string>, times: number[]) {
  return (await httpsCallable<object, OpenPublicTest>(functions, "submit_public_test")({ token, attempt, answers, times })).data;
}

export async function claimPublicTest(token: string, attempt: string) {
  return (await httpsCallable<object, { saved: boolean; already?: boolean; rank: number }>(functions, "claim_public_test")({ token, attempt })).data;
}

/** Admin only: a social media post of one question from a deck. */
export async function createQuestionPost(deckId: string, questionId: string) {
  return (await httpsCallable<object, QuestionPost>(functions, "create_question_post", { timeout: 120_000 })({ deckId, questionId })).data;
}

export async function listQuestionPosts(deckId?: string) {
  return (await httpsCallable<object, { posts: QuestionPost[] }>(functions, "list_question_posts")(deckId ? { deckId } : {})).data.posts;
}

export async function deleteQuestionPost(token: string) {
  await httpsCallable(functions, "delete_question_post", { timeout: 120_000 })({ token });
}

/** Admin only: the latest daily Instagram Reels, newest first, and today's date in Eastern time. */
export async function listReels() {
  return (await httpsCallable<void, { reels: DailyReel[]; today: string }>(functions, "admin_list_reels")()).data;
}

/** Admin only: another Reel today, on the next theme. Claude writes it and the server animates it, about a minute. */
export async function makeReel() {
  return (await httpsCallable<void, DailyReel>(functions, "admin_make_reel", { timeout: 540_000 })()).data;
}

/** No sign-in. `count: false` opens it without counting a view, for a reload. */
export async function openQuestionPost(token: string, count = true) {
  return (await httpsCallable<object, OpenQuestionPost>(functions, "open_question_post")({ token, count })).data;
}

export async function checkPostAnswer(token: string, index: number, answer: string) {
  return (await httpsCallable<object, PostAnswer>(functions, "check_post_answer")({ token, index, answer })).data;
}

/** Copies a question post's deck into the signed-in account (once). */
export async function savePostDeck(token: string) {
  return (await httpsCallable<object, { deckId: string; saved: boolean }>(functions, "save_post_deck", { timeout: 60_000 })({ token })).data;
}

export async function reportProblem(message: string, page: string) {
  return (await httpsCallable<{ message: string; page: string }, ProblemReport>(functions, "report_problem")({ message, page })).data;
}

/** Users get their own reports (markRead clears the reply notification); the admin gets all of them. */
export async function listReports(markRead = false) {
  return (await httpsCallable<{ markRead: boolean }, { reports: ProblemReport[] }>(functions, "list_reports")({ markRead })).data.reports;
}

export async function replyReport(id: string, text: string) {
  await httpsCallable<{ id: string; text: string }, { ok: boolean }>(functions, "reply_report")({ id, text });
}

export async function adminReplyReport(args: { id: string; text: string; resolve: boolean }) {
  await httpsCallable<typeof args, { ok: boolean }>(functions, "admin_reply_report")(args);
}

export async function adminOfferPromotion(args: { uid: string; plan: PlanId; months: number; note: string }) {
  return (await httpsCallable<typeof args, PromotionOffer>(functions, "admin_offer_promotion")(args)).data;
}

/** Withdraws an unanswered offer and ends a running promotion now. */
export async function adminEndPromotion(uid: string) {
  await httpsCallable<{ uid: string }, { ok: boolean }>(functions, "admin_end_promotion")({ uid });
}

export async function respondPromotion(id: string, accept: boolean) {
  return (await httpsCallable<{ id: string; accept: boolean }, { accepted: boolean; endsAt?: number }>(functions, "respond_promotion")({ id, accept })).data;
}

/** One heartbeat for a minute of active use. The server ignores extra beats inside the same minute. */
export async function recordActivity() {
  await httpsCallable<void, { counted: boolean }>(functions, "record_activity")();
}

export async function adminListAccounts() {
  return (await httpsCallable<void, { accounts: AdminAccount[]; plans: Record<PlanId, PlanLimits> }>(functions, "admin_list_accounts")()).data;
}

type EngagementMeta = { scoring: ScoreRule[]; channels: Record<EngagementChannel, string> };

export async function adminEngagement() {
  return (await httpsCallable<object, EngagementMeta & { users: EngagementUser[]; links: { active: EngagementLink[]; signups: EngagementLink[] } }>(functions, "admin_engagement", { timeout: 300_000 })({})).data;
}

/** Admin: every quiz link anyone has made, newest first, with its owner. */
export async function adminListLinks() {
  return (await httpsCallable<object, { links: EngagementLink[] }>(functions, "admin_list_links", { timeout: 300_000 })({})).data.links;
}

export async function adminUserEngagement(uid: string) {
  return (await httpsCallable<{ uid: string }, EngagementMeta & { user: EngagementUser }>(functions, "admin_engagement", { timeout: 300_000 })({ uid })).data;
}

/** Admin: the credit balance read off the Anthropic console; spending is counted again from now. */
export async function adminSetCredit(balanceUsd: number) {
  return (await httpsCallable<{ balanceUsd: number }, ClaudeCredit>(functions, "admin_set_credit")({ balanceUsd })).data;
}

/** accessCode: a code to set, "generate" for a random one, or null to go back to the shared code. */
export interface AccountUpdate {
  uid: string;
  plan?: PlanId;
  status?: "active" | "suspended";
  accessCode?: string | null;
  resetDecks?: boolean;
}

export async function adminUpdateAccount(update: AccountUpdate) {
  await httpsCallable<AccountUpdate, { ok: boolean }>(functions, "admin_update_account")(update);
}

/** Permanently deletes an account's sign-in, decks, practice history and settings. */
export async function adminDeleteAccount(uid: string) {
  return (await httpsCallable<{ uid: string }, { ok: boolean; decks: number; sessions: number }>(functions, "admin_delete_account", { timeout: 300_000 })({ uid })).data;
}

export async function requestUpgrade(plan: PlanId, message: string) {
  await httpsCallable<{ plan: PlanId; message: string }, { id: string }>(functions, "request_upgrade")({ plan, message });
}

/** A Square payment link for this student and plan. Paying it switches the plan on its own. */
export async function createCheckout(plan: PlanId) {
  return (await httpsCallable<{ plan: PlanId }, { url: string }>(functions, "create_checkout")({ plan })).data.url;
}

/** Students get their own requests (markRead clears the reply notification); the admin gets all of them. */
export async function listUpgradeRequests(markRead = false) {
  return (await httpsCallable<{ markRead: boolean }, { requests: UpgradeRequest[] }>(functions, "list_upgrade_requests")({ markRead })).data.requests;
}

/** Deletes a whole request, or just one message when `message` names it by position and time. */
export async function adminDeleteUpgrade(id: string, message?: { index: number; at: number | null }) {
  await httpsCallable<object, { ok: boolean }>(functions, "admin_delete_upgrade")(message ? { id, ...message } : { id });
}

export async function adminReplyUpgrade(args: { id: string; reply: string; approve: boolean }) {
  await httpsCallable<typeof args, { ok: boolean }>(functions, "admin_reply_upgrade")(args);
}

/** A student writes back on one of their requests. */
export async function replyUpgrade(id: string, text: string) {
  await httpsCallable<{ id: string; text: string }, { ok: boolean }>(functions, "reply_upgrade")({ id, text });
}

/** Deletes the deck with its questions and practice history. It still counts toward the plan's decks. */
export async function deleteDeck(deckId: string) {
  return (await httpsCallable<{ deckId: string }, { ok: boolean; sessions: number }>(functions, "delete_deck", { timeout: 120_000 })({ deckId })).data;
}

export const MAX_TITLE = 80;

/** Renames one of your own decks. Copies already made from it (tests, challenges, links) keep the old name. */
export async function renameDeck(deckId: string, title: string) {
  return updateDoc(doc(db, "decks", deckId), { title: title.trim().slice(0, MAX_TITLE) });
}

/** Copies one of your decks and its questions as a new deck named "<name> (copy)". Copies don't count toward the plan. */
export async function duplicateDeck(deckId: string) {
  return (await httpsCallable<{ deckId: string }, { deckId: string; title: string }>(functions, "duplicate_deck", { timeout: 120_000 })({ deckId })).data;
}

/** Shares one of your decks with the registered user who has this email. */
export async function shareDeck(deckId: string, email: string) {
  return (await httpsCallable<{ deckId: string; email: string }, { added: boolean; shares: DeckShare[] }>(functions, "share_deck")({ deckId, email })).data;
}

export async function listDeckShares(deckId: string) {
  return (await httpsCallable<{ deckId: string }, { shares: DeckShare[] }>(functions, "list_deck_shares")({ deckId })).data.shares;
}

/** The owner stops sharing with `uid`; without `uid`, removes a deck someone shared with you from your decks. */
export async function unshareDeck(deckId: string, uid?: string) {
  return (await httpsCallable<object, { ok: boolean; shares: DeckShare[] }>(functions, "unshare_deck", { timeout: 60_000 })(uid ? { deckId, uid } : { deckId })).data.shares;
}

/** Adds a ready-made deck so a new student can try practice before generating their own. */
export async function addSampleDeck(uid: string): Promise<string> {
  const deckRef = doc(collection(db, "decks"));
  const batch = writeBatch(db);
  const { questions, ...meta } = SAMPLE_DECK;
  batch.set(deckRef, { ...meta, ownerId: uid, questionCount: questions.length, source: "sample", createdAt: serverTimestamp() });
  questions.forEach((q, i) => batch.set(doc(collection(deckRef, "questions")), { ...q, order: i, verified: true }));
  await batch.commit();
  return deckRef.id;
}

export async function startSession(opts: {
  uid: string;
  deck: Deck;
  mode: Mode;
  questionIds: string[];
  timeLimitSec: number;
}): Promise<string> {
  const ref = await addDoc(collection(db, "sessions"), {
    ownerId: opts.uid,
    deckId: opts.deck.id,
    deckTitle: opts.deck.title,
    mode: opts.mode,
    questionIds: opts.questionIds,
    timeLimitSec: opts.timeLimitSec,
    startedAtMs: Date.now(),
    startedAt: serverTimestamp(),
    currentIndex: 0,
    answers: {},
    timings: { 0: { startedAt: 0, spentMs: 0 } },
    visitStartedAt: 0,
    status: "active",
  });
  return ref.id;
}

export async function getSession(id: string): Promise<PracticeSession | null> {
  const d = await getDoc(doc(db, "sessions", id));
  return d.exists() ? ({ id: d.id, ...d.data() } as PracticeSession) : null;
}

export async function listSessions(uid: string, deckId?: string): Promise<PracticeSession[]> {
  const snap = await getDocs(query(collection(db, "sessions"), where("ownerId", "==", uid), where("status", "==", "completed")));
  const all = snap.docs.map((d) => ({ mode: "practice", ...d.data(), id: d.id }) as PracticeSession);
  return deckId ? all.filter((s) => s.deckId === deckId) : all;
}

export function saveAnswer(sessionId: string, index: number, answer: string) {
  return updateDoc(doc(db, "sessions", sessionId), { [`answers.${index}`]: answer });
}

/** Saves a move between questions (forwards, backwards or a jump). */
export function saveNavigation(sessionId: string, nav: Pick<PracticeSession, "timings" | "currentIndex" | "visitStartedAt">) {
  return updateDoc(doc(db, "sessions", sessionId), { ...nav });
}

export async function finishSession(s: PracticeSession, questions: Question[], reason: EndReason, usedSec: number) {
  const byId = new Map(questions.map((q) => [q.id, q]));
  const results: Record<string, boolean> = {};
  s.questionIds.forEach((qid, i) => {
    const q = byId.get(qid);
    results[i] = q ? isCorrect(q, s.answers[i]) : false;
  });
  const score = Object.values(results).filter(Boolean).length;
  // Close the visit in progress so every question's time is final.
  const closed = { ...s, ...moveTo(s, s.currentIndex, Math.round(usedSec * 1000)), status: "completed" as const };
  const { timings } = closed;
  // Per-concept totals for the questions the student opened, used for weak-topic suggestions.
  const conceptStats: Record<string, ConceptStat> = {};
  s.questionIds.forEach((qid, i) => {
    const q = byId.get(qid);
    if (!q || !opened(closed, i)) return;
    const c = (conceptStats[q.concept] ??= { attempted: 0, correct: 0, seconds: 0 });
    c.attempted += 1;
    c.correct += results[i] ? 1 : 0;
    c.seconds += secondsOn(closed, i, 0) ?? 0;
  });
  await updateDoc(doc(db, "sessions", s.id), {
    status: "completed",
    endReason: reason,
    usedSec,
    score,
    accuracy: score / s.questionIds.length,
    results,
    conceptStats,
    timings,
    answers: s.answers,
    completedAt: serverTimestamp(),
  });
}
