import { httpsCallable } from "firebase/functions";
import type { Figure as FigureSpec } from "./types";
import { functions } from "./firebase";

/** SAT and PSAT mock tests: types, calls and what the browser remembers between visits. See functions/mock_exams.py. */

export type MockExam = "sat" | "psat";
export type MockStage = "rw1" | "rw2" | "m1" | "m2" | "done";
export type ModuleKey = "rw1" | "rw2e" | "rw2h" | "m1" | "m2e" | "m2h";

export interface MockLayout {
  exam: MockExam;
  examName: string;
  sections: { id: "rw" | "math"; name: string; questions: number; minutes: number }[];
  breakMinutes: number;
  sectionRange: [number, number];
  totalRange: [number, number];
  totalQuestions: number;
  totalMinutes: number;
}

export interface MockQuestion {
  passage: string;
  prompt: string;
  math: string;
  figure?: FigureSpec | null;
  type: "choice" | "numeric";
  choices: string[];
  pair: boolean;
}

export interface Tally {
  name: string;
  right: number;
  total: number;
  pct: number;
  domain?: string;
  section?: string;
}

export interface MockAnalysis {
  sections: Tally[];
  domains: Tally[];
  skills: Tally[];
  difficulty: { name: string; right: number; total: number }[];
  strong: Tally[];
  weak: Tally[];
  questions: number;
}

export interface MockScores {
  rw: number;
  math: number;
  total: number;
}

export interface ReviewQuestion extends MockQuestion {
  stage: MockStage;
  number: number;
  domain: string;
  skill: string;
  difficulty: string;
  answer: string;
  correct: boolean;
  answerDisplay: string;
  steps: { description: string; expression: string }[];
}

export interface MockResult {
  scores: MockScores;
  sectionRange: [number, number];
  totalRange: [number, number];
  route: { rw?: "easier" | "harder"; math?: "easier" | "harder" };
  modules: { stage: MockStage; section: "rw" | "math"; level: string; right: number; total: number }[];
  completedAt: number;
  saved: boolean;
  /** The result is saved to the account looking at it: analysis and review come with it. */
  mine: boolean;
  analysis?: MockAnalysis;
  review?: ReviewQuestion[];
}

export interface MockModuleInfo {
  section: "rw" | "math";
  sectionName: string;
  number: 1 | 2;
  questions: number;
  minutes: number;
}

export interface OpenMock extends MockLayout {
  token: string;
  title: string;
  closed: boolean;
  ready: boolean;
  attempt?: string;
  stage?: MockStage;
  saved?: boolean;
  module?: MockModuleInfo;
  started?: boolean;
  breakFromMs?: number | null;
  now?: number;
  remainingSec?: number;
  questions?: MockQuestion[];
  result?: MockResult;
}

export interface MyMockRow {
  attempt: string;
  token: string;
  title: string;
  exam: MockExam;
  examName: string;
  startedAt: number;
  completedAt?: number;
  scores?: MockScores;
  sectionRange?: [number, number];
  stage?: MockStage;
}

export interface MyMocks {
  finished: MyMockRow[];
  inProgress: MyMockRow[];
  analysis: MockAnalysis;
  available: { token: string; title: string; exam: MockExam; examName: string }[];
  layouts: Record<MockExam, MockLayout>;
}

export interface AdminMockModule {
  status: "empty" | "building" | "ready" | "failed";
  count?: number;
  dropped?: number;
  error?: string;
  target: number;
}

export interface AdminMockLink {
  token: string;
  label: string;
  listed: boolean;
  closed: boolean;
  createdAt: number;
  plays: number;
  finished: number;
}

export interface AdminMock {
  id: string;
  exam: MockExam;
  examName: string;
  title: string;
  createdAt: number;
  modules: Record<ModuleKey, AdminMockModule>;
  ready: boolean;
  attempts: number;
  links: AdminMockLink[];
}

export interface AdminMockQuestion extends MockQuestion {
  module: ModuleKey;
  domain: string;
  skill: string;
  difficulty: string;
  answerDisplay: string;
  steps: { description: string; expression: string }[];
}

export const MODULE_KEYS: ModuleKey[] = ["rw1", "rw2e", "rw2h", "m1", "m2e", "m2h"];
export const MODULE_NAMES: Record<ModuleKey, string> = {
  rw1: "Reading and Writing, module 1",
  rw2e: "Reading and Writing, module 2 (easier)",
  rw2h: "Reading and Writing, module 2 (harder)",
  m1: "Math, module 1",
  m2e: "Math, module 2 (easier)",
  m2h: "Math, module 2 (harder)",
};
export const STAGE_NAMES: Record<Exclude<MockStage, "done">, string> = {
  rw1: "Reading and Writing · Module 1",
  rw2: "Reading and Writing · Module 2",
  m1: "Math · Module 1",
  m2: "Math · Module 2",
};

/** Shown wherever the tests are: they're ours, not the College Board's. */
export const TRADEMARK_NOTE =
  "SAT® and PSAT/NMSQT® are trademarks registered by the College Board, which is not affiliated with, and does not endorse, MathSprint. These practice tests and their questions are original to MathSprint.";

const call = <I, O>(name: string, timeout?: number) => async (data: I) => (await httpsCallable<I, O>(functions, name, timeout ? { timeout } : undefined)(data)).data;

export const openMock = call<{ token: string; attempt?: string; start?: boolean; begin?: boolean }, OpenMock>("open_mock");
export const submitMockModule = call<{ token: string; attempt: string; stage: MockStage; answers: Record<string, string>; times: number[] }, OpenMock>("submit_mock_module");
export const claimMock = call<{ token: string; attempt: string }, OpenMock>("claim_mock");
export const myMockTests = call<object, MyMocks>("my_mock_tests", 60_000);

export const adminListMocks = call<object, { tests: AdminMock[]; exams: MockLayout[] }>("admin_list_mocks", 120_000);
export const adminCreateMock = call<{ exam: MockExam; title: string }, AdminMock>("admin_create_mock");
/** Claude writes one module; a big Reading and Writing module can take several minutes. */
export const adminBuildMockModule = call<{ testId: string; module: ModuleKey }, AdminMock>("admin_build_mock_module", 1_800_000);
export const adminGetMock = call<{ testId: string }, AdminMock & { questions: Record<ModuleKey, AdminMockQuestion[]> }>("admin_get_mock", 60_000);
export const adminDeleteMock = call<{ testId: string }, { ok: boolean }>("admin_delete_mock", 300_000);
export const adminCreateMockLink = call<{ testId: string; label: string; listed: boolean }, AdminMock>("admin_create_mock_link");
export const adminUpdateMockLink = call<{ token: string; listed?: boolean; closed?: boolean }, AdminMock>("admin_update_mock_link");

export const mockLink = (token: string) => `${window.location.origin}/mock/${token}`;

// The try this browser is on for each link, so a refresh or a closed tab comes back to it.
const attemptKey = (token: string) => `ms.mock.${token}`;
export const answersKey = (token: string, attempt: string, stage: MockStage) => `ms.mock.${token}.${attempt}.${stage}`;

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function write(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    /* storage blocked */
  }
}

export const savedMockAttempt = (token: string) => read(attemptKey(token));
export const saveMockAttempt = (token: string, attempt: string) => write(attemptKey(token), attempt);
export const forgetMockAttempt = (token: string) => write(attemptKey(token), null);

// A try taken signed out, to save to the account once they sign up or sign in.
const CLAIM_KEY = "ms.mock.claim";
export function rememberMockClaim(token: string, attempt: string) {
  write(CLAIM_KEY, JSON.stringify({ token, attempt }));
}
export function pendingMockClaim(): { token: string; attempt: string } | null {
  try {
    const v = JSON.parse(read(CLAIM_KEY) || "null");
    return v && typeof v.token === "string" && typeof v.attempt === "string" ? v : null;
  } catch {
    return null;
  }
}
export const clearMockClaim = () => write(CLAIM_KEY, null);
