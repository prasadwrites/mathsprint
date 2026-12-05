import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { onAuthStateChanged, type User } from "firebase/auth";
import MockModule from "../components/MockModule";
import { MockAnalysisView, MockReview, MockScore } from "../components/MockAnalysis";
import { Brand } from "../components/TopBar";
import { auth } from "../lib/firebase";
import { formatClock } from "../lib/pace";
import { tagSignupRef } from "../lib/signupRef";
import {
  STAGE_NAMES,
  TRADEMARK_NOTE,
  answersKey,
  claimMock,
  forgetMockAttempt,
  openMock,
  rememberMockClaim,
  saveMockAttempt,
  savedMockAttempt,
  submitMockModule,
  type OpenMock,
} from "../lib/mock";

function useAuthUser() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  useEffect(() => onAuthStateChanged(auth, setUser), []);
  return user;
}

/** Before the test: what it is, how it's laid out, and the start button. */
function Landing({ t, user, onStart, busy }: { t: OpenMock; user: User | null; onStart: () => void; busy: boolean }) {
  const navigate = useNavigate();
  return (
    <div className="stack">
      <div>
        <div className="eyebrow">Free {t.examName} practice test</div>
        <h1>{t.title}</h1>
        <p className="muted" style={{ marginTop: 8 }}>
          A full-length practice test laid out like the digital {t.examName}: two sections, two modules each, the same number of questions
          and the same time limits. Your second module in each section is easier or harder depending on how the first one goes.
        </p>
      </div>
      <div className="panel">
        <table className="mock-layout">
          <thead>
            <tr><th>Section</th><th>Modules</th><th>Questions</th><th>Time</th></tr>
          </thead>
          <tbody>
            {t.sections.map((s) => (
              <tr key={s.id}>
                <td>{s.name}</td>
                <td>2</td>
                <td className="mono">{s.questions} + {s.questions}</td>
                <td className="mono">{s.minutes} + {s.minutes} min</td>
              </tr>
            ))}
            <tr><td>Break</td><td /><td /><td className="mono">{t.breakMinutes} min</td></tr>
            <tr className="mock-layout-total">
              <td>Total</td><td>4</td><td className="mono">{t.totalQuestions}</td><td className="mono">{Math.floor(t.totalMinutes / 60)} h {t.totalMinutes % 60} min</td>
            </tr>
          </tbody>
        </table>
      </div>
      <ul className="mock-facts">
        <li>Scores on the {t.totalRange[0]} to {t.totalRange[1]} scale, with a score for each section.</li>
        <li>Math has a calculator (Desmos opens in a new window) and a reference sheet on every question.</li>
        <li>Each module has its own clock and hands itself in when time runs out. Your answers are kept on this device if you lose your connection.</li>
      </ul>
      {t.closed || !t.ready ? (
        <p className="signin-note">This test isn't taking new tries right now.</p>
      ) : (
        <div className="panel stack cta-panel">
          {user ? (
            <p>Signed in as <b>{user.email}</b>. Your score is saved to your account, with your strong and weak areas.</p>
          ) : (
            <p>
              No account needed: anyone can take it and see their score. <b>Sign up free</b> (now or after the test) to save your scores, track your
              progress from test to test, and see your strong and weak areas.
            </p>
          )}
          <div className="row">
            <button type="button" className="btn btn-primary btn-big" disabled={busy} onClick={onStart}>
              {busy ? "Starting…" : "Start the test"}
            </button>
            {!user && (
              <button
                type="button"
                className="btn-link"
                onClick={() => {
                  rememberMockClaim(t.token, "");
                  tagSignupRef("mock-test");
                  navigate("/");
                }}
              >
                Sign up or sign in first
              </button>
            )}
          </div>
          <p className="muted small">Plan about 2 hours 25 minutes. It's free on every plan.</p>
        </div>
      )}
    </div>
  );
}

/** Mid-test: save the try to an account so the student can stop and finish later, on any device. Signed out, they sign
 * up (or sign in) and come straight back to the test; signed in, one press saves it. */
function SaveProgress({
  t,
  user,
  onSave,
  busy,
  during,
  onClose,
}: {
  t: OpenMock;
  user: User | null;
  onSave: () => void;
  busy: boolean;
  during?: boolean;
  onClose?: () => void;
}) {
  const navigate = useNavigate();
  if (t.saved) {
    if (during) return null;
    return (
      <p className="mock-saved">
        ✓ <b>Your progress is saved to your account.</b> You can stop here and finish later on any device: sign in and open{" "}
        <Link to="/practice-tests">SAT &amp; PSAT</Link>.
      </p>
    );
  }
  return (
    <section className="panel stack cta-panel mock-save" aria-label="Save your progress">
      <div className="row spread">
        <h2>Save your progress</h2>
        {onClose && (
          <button type="button" className="btn btn-small" onClick={onClose}>
            Keep testing
          </button>
        )}
      </div>
      <p>
        {user ? "Save this test to your account" : <><b>Sign up free</b> (or sign in) to save this test</>} and you can stop at any point and pick
        up where you left off later, on this device or another one. You also get your score saved, your strong and weak areas, and your progress
        from test to test.
      </p>
      {during && (
        <p className="muted small">
          The module clock keeps running while you {user ? "save" : "sign up"}, and you come straight back to this question. Your answers in this
          module stay on this device until you hand it in, so to switch devices, stop between modules.
        </p>
      )}
      <div>
        {user ? (
          <button type="button" className="btn btn-primary" disabled={busy} onClick={onSave}>
            {busy ? "Saving…" : "Save to my account"}
          </button>
        ) : (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              rememberMockClaim(t.token, t.attempt!);
              tagSignupRef("mock-test");
              navigate("/");
            }}
          >
            Sign up free to save my progress
          </button>
        )}
      </div>
    </section>
  );
}

/** Between modules: the module about to start, or the break before Math. */
function Between({ t, user, onBegin, onSave, busy }: { t: OpenMock; user: User | null; onBegin: () => void; onSave: () => void; busy: boolean }) {
  const m = t.module!;
  const [now, setNow] = useState(Date.now());
  const offset = (t.now ?? Date.now()) - Date.now(); // the server's clock, so the break is right on a wrong device clock
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(id);
  }, []);
  const breakLeft = t.breakFromMs ? Math.max(0, t.breakMinutes * 60 - (now + offset - t.breakFromMs) / 1000) : null;
  return (
    <div className="stack">
      {breakLeft !== null && (
        <div className="panel stack mock-break">
          <div className="eyebrow">Break</div>
          <div className="mock-total mono">{formatClock(breakLeft)}</div>
          <p className="muted">
            Reading and Writing is done. Take your {t.breakMinutes}-minute break: stand up, get some water. Math starts when you press resume, and you
            can resume early.
          </p>
        </div>
      )}
      <div className="panel stack">
        <div className="eyebrow">{t.title}</div>
        <h1>{STAGE_NAMES[t.stage as keyof typeof STAGE_NAMES]}</h1>
        <p>
          <b>{m.questions} questions</b> in <b>{m.minutes} minutes</b>.{" "}
          {m.section === "rw"
            ? "Each question has a short passage (or a pair of passages) and four choices. Read the passage, then pick the best answer."
            : "Most questions have four choices; for the rest you type your answer. Use the calculator and reference sheet whenever you like."}
        </p>
        <p className="muted small">The clock starts when you press start and keeps running if you leave the page. Unanswered questions count as wrong, so answer every one.</p>
        <div>
          <button type="button" className="btn btn-primary btn-big" disabled={busy} onClick={onBegin}>
            {busy ? "Starting…" : breakLeft !== null ? "Resume testing" : "Start module"}
          </button>
        </div>
      </div>
      {/* The module clock hasn't started, so this is the best moment to stop and save. */}
      <SaveProgress t={t} user={user} onSave={onSave} busy={busy} />
    </div>
  );
}

function Result({ t, user, onSave, busy }: { t: OpenMock; user: User | null; onSave: () => void; busy: boolean }) {
  const navigate = useNavigate();
  const r = t.result!;
  return (
    <div className="stack">
      <div>
        <div className="eyebrow">{t.title}</div>
        <h1>Your estimated score</h1>
      </div>
      <MockScore result={r} examName={t.examName} />
      {r.mine && r.analysis ? (
        <>
          <section className="panel stack">
            <div className="row spread">
              <h2>Strong and weak areas</h2>
              <Link to="/practice-tests">All my practice tests →</Link>
            </div>
            <MockAnalysisView analysis={r.analysis} />
          </section>
          <MockReview result={r} />
        </>
      ) : r.saved && user ? (
        <p className="signin-note">This result is saved to another account.</p>
      ) : (
        <section className="panel stack cta-panel make-own">
          <h2>Save this score and see where to improve</h2>
          <p>
            With a free account you get your strong and weak areas by skill, every question with its answer and explanation, and your progress from
            test to test. No card needed.
          </p>
          <div>
            {user ? (
              <button type="button" className="btn btn-primary btn-big" disabled={busy} onClick={onSave}>
                {busy ? "Saving…" : "Save to my account"}
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-primary btn-big"
                onClick={() => {
                  rememberMockClaim(t.token, t.attempt!);
                  tagSignupRef("mock-test");
                  navigate("/");
                }}
              >
                Sign up free to save it
              </button>
            )}
          </div>
        </section>
      )}
      <p className="muted small">
        Scores are estimates: every question counts here (the real test has a few unscored questions), and the score comes from your right answers
        in each module and which second module you got, not the College Board's own scoring.
      </p>
    </div>
  );
}

/** A public SAT or PSAT mock test link. No sign-in needed to take it; signed-in students' scores are saved. */
export default function MockTest() {
  const { token = "" } = useParams();
  const [params] = useSearchParams();
  const user = useAuthUser();
  const [t, setT] = useState<OpenMock | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false); // the "Save progress" panel open during a module

  const show = useCallback(
    (next: OpenMock) => {
      if (next.attempt) saveMockAttempt(token, next.attempt);
      setT(next);
    },
    [token],
  );

  useEffect(() => {
    if (user === undefined) return;
    const attempt = params.get("a") || savedMockAttempt(token) || undefined;
    openMock({ token, attempt })
      .then(show)
      .catch((e) => setError((e as Error).message || "This test link doesn't work."));
  }, [token, user, params, show]);

  const act = async (fn: () => Promise<OpenMock>) => {
    setBusy(true);
    setError("");
    try {
      show(await fn());
    } catch (e) {
      setError((e as Error).message || "That didn't work. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const send = async (answers: Record<string, string>, times: number[]) => {
    const stage = t!.stage!;
    let next = await submitMockModule({ token, attempt: t!.attempt!, stage, answers, times });
    try {
      localStorage.removeItem(answersKey(token, t!.attempt!, stage));
    } catch {
      /* ignore */
    }
    // On the real test module 2 follows module 1 straight away; only the break comes between the sections.
    if (!next.started && (next.stage === "rw2" || next.stage === "m2")) next = await openMock({ token, attempt: next.attempt, begin: true });
    show(next);
    window.scrollTo(0, 0);
  };

  const testing = t?.started && t.questions && t.stage && t.stage !== "done";
  const save = () => act(() => claimMock({ token, attempt: t!.attempt! }));
  return (
    <div className="wrap" style={{ maxWidth: testing ? 1200 : 820 }}>
      <div className="stack">
        {!testing && <Brand small />}
        {!t ? (
          error ? <p className="error">{error}</p> : <span className="spinner" />
        ) : t.result ? (
          <Result t={t} user={user ?? null} busy={busy} onSave={save} />
        ) : testing ? (
          <>
          {saving && !t.saved && (
            <SaveProgress t={t} user={user ?? null} busy={busy} onSave={save} during onClose={() => setSaving(false)} />
          )}
          <MockModule
            key={`${t.attempt}-${t.stage}`}
            storeKey={answersKey(token, t.attempt!, t.stage!)}
            title={STAGE_NAMES[t.stage as keyof typeof STAGE_NAMES]}
            section={t.module!.section}
            questions={t.questions!}
            remainingSec={t.remainingSec ?? 0}
            send={send}
            tools={
              t.saved ? (
                <span className="mock-saved-tag" title="Saved to your account: you can stop between modules and finish later on any device">
                  ✓ Saved
                </span>
              ) : (
                <button
                  type="button"
                  className="btn btn-small"
                  aria-pressed={saving}
                  onClick={() => {
                    setSaving(!saving);
                    window.scrollTo(0, 0);
                  }}
                >
                  Save progress
                </button>
              )
            }
          />
          </>
        ) : t.attempt && t.module ? (
          <>
            <Between t={t} user={user ?? null} busy={busy} onSave={save} onBegin={() => act(() => openMock({ token, attempt: t.attempt, begin: true }))} />
            <button
              type="button"
              className="btn-link small"
              onClick={() => {
                forgetMockAttempt(token);
                window.location.assign(`/mock/${token}`);
              }}
            >
              Leave this try and start over
            </button>
          </>
        ) : (
          <Landing t={t} user={user ?? null} busy={busy} onStart={() => act(() => openMock({ token, start: true }))} />
        )}
        {error && t && <p className="error">{error}</p>}
        {!testing && <p className="muted small">{TRADEMARK_NOTE}</p>}
      </div>
    </div>
  );
}
