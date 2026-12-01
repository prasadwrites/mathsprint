import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import TopBar, { Chip } from "../components/TopBar";
import Figure from "../components/Figure";
import { Passage } from "../components/MockModule";
import {
  MODULE_KEYS,
  MODULE_NAMES,
  adminBuildMockModule,
  adminCreateMock,
  adminCreateMockLink,
  adminDeleteMock,
  adminGetMock,
  adminListMocks,
  adminUpdateMockLink,
  mockLink,
  type AdminMock,
  type AdminMockQuestion,
  type MockExam,
  type MockLayout,
  type ModuleKey,
} from "../lib/mock";

function Questions({ id }: { id: string }) {
  const [qs, setQs] = useState<Record<ModuleKey, AdminMockQuestion[]> | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    adminGetMock({ testId: id }).then((r) => setQs(r.questions)).catch((e) => setError((e as Error).message));
  }, [id]);
  if (error) return <p className="error">{error}</p>;
  if (!qs) return <span className="spinner" />;
  return (
    <div className="stack">
      {MODULE_KEYS.map((k) => (
        <details key={k}>
          <summary><b>{MODULE_NAMES[k]}</b> <span className="muted">({qs[k].length} questions)</span></summary>
          {qs[k].map((q, i) => (
            <div className="review-item" key={i}>
              <div className="review-head">
                <b>{i + 1}. {q.skill}</b>
                <span className="muted small">{q.domain} · {q.difficulty} · {q.type === "choice" ? "multiple choice" : "typed answer"}</span>
              </div>
              {q.passage && <Passage text={q.passage} />}
              {q.figure && <Figure figure={q.figure} small />}
              <p><b>{q.prompt}</b> {q.math && <span className="mono">{q.math}</span>}</p>
              {q.type === "choice" && (
                <ol type="A" className="mock-review-choices">
                  {q.choices.map((c) => <li key={c} className={c === q.answerDisplay ? "right" : ""}>{c}</li>)}
                </ol>
              )}
              <p><span className="muted">Answer:</span> <b>{q.answerDisplay}</b></p>
              <p className="muted small">{q.steps.map((s) => `${s.description} ${s.expression}`.trim()).join(" ")}</p>
            </div>
          ))}
        </details>
      ))}
    </div>
  );
}

function TestPanel({ test, onChange, onDeleted }: { test: AdminMock; onChange: (t: AdminMock) => void; onDeleted: () => void }) {
  const [building, setBuilding] = useState<Set<ModuleKey>>(new Set());
  const [errors, setErrors] = useState<Partial<Record<ModuleKey, string>>>({});
  const [label, setLabel] = useState("");
  const [listed, setListed] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showQs, setShowQs] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [copied, setCopied] = useState("");

  const build = useCallback(
    async (keys: ModuleKey[]) => {
      setBuilding((b) => new Set([...b, ...keys]));
      await Promise.all(
        keys.map(async (k) => {
          setErrors((e) => ({ ...e, [k]: "" }));
          try {
            onChange(await adminBuildMockModule({ testId: test.id, module: k }));
          } catch (e) {
            setErrors((x) => ({ ...x, [k]: (e as Error).message || "That module didn't build. Try again." }));
          } finally {
            setBuilding((b) => new Set([...b].filter((x) => x !== k)));
          }
        }),
      );
      // Each build returned the test as it was then; read it once more so every module shows its latest state.
      adminListMocks({}).then((r) => { const t = r.tests.find((x) => x.id === test.id); if (t) onChange(t); }).catch(() => {});
    },
    [test.id, onChange],
  );

  const act = async (fn: () => Promise<AdminMock>) => {
    setBusy(true);
    setError("");
    try {
      onChange(await fn());
    } catch (e) {
      setError((e as Error).message || "That didn't work.");
    } finally {
      setBusy(false);
    }
  };

  const todo = MODULE_KEYS.filter((k) => test.modules[k].status !== "ready" && test.modules[k].status !== "building" && !building.has(k));
  const locked = test.attempts > 0;
  return (
    <section className="panel stack">
      <div className="row spread">
        <div>
          <div className="eyebrow">{test.examName}</div>
          <h2>{test.title}</h2>
        </div>
        <span className="muted small">{test.attempts} {test.attempts === 1 ? "try" : "tries"} so far</span>
      </div>

      <div className="mock-modules">
        {MODULE_KEYS.map((k) => {
          const m = test.modules[k];
          const now = building.has(k) || m.status === "building";
          return (
            <div key={k} className="mock-module-row">
              <span>{MODULE_NAMES[k]}</span>
              {now ? (
                <Chip tone="warn"><span className="spinner" style={{ width: 12, height: 12, borderWidth: 2 }} /> Claude is writing it</Chip>
              ) : m.status === "ready" ? (
                <Chip tone={m.count === m.target ? "good" : "warn"}>{m.count}/{m.target} questions</Chip>
              ) : m.status === "failed" ? (
                <Chip tone="bad">Failed</Chip>
              ) : (
                <Chip>Not built</Chip>
              )}
              {!locked && !now && (
                <button type="button" className="btn btn-small" onClick={() => build([k])}>
                  {m.status === "ready" ? "Rebuild" : "Build"}
                </button>
              )}
              {(errors[k] || (m.status === "failed" && m.error)) && <span className="error small mock-module-error">{errors[k] || m.error}</span>}
            </div>
          );
        })}
      </div>
      {!locked && todo.length > 0 && (
        <div className="row">
          <button type="button" className="btn btn-primary" onClick={() => build(todo)}>
            Build {todo.length === 6 ? "all 6 modules" : `the ${todo.length} remaining modules`}
          </button>
          <span className="muted small">Claude writes about 147 questions, all at once. It takes 5 to 15 minutes and uses Claude credit. Keep this page open.</span>
        </div>
      )}
      {locked && <p className="muted small">People have taken this test, so its questions are fixed. Make a new test for new questions.</p>}

      <div>
        <button type="button" className="btn-link" onClick={() => setShowQs(!showQs)}>{showQs ? "Hide the questions" : "Look over the questions and answers"}</button>
        {showQs && <Questions id={test.id} />}
      </div>

      <div className="stack" style={{ gap: 10 }}>
        <h3>Public links</h3>
        {test.links.map((l) => (
          <div key={l.token} className="mock-link-row">
            <div style={{ minWidth: 0 }}>
              <b>{l.label || "Link"}</b> {l.closed && <Chip tone="bad">Closed</Chip>} {l.listed && !l.closed && <Chip tone="good">On students' page</Chip>}
              <div className="invite-link">{mockLink(l.token)}</div>
              <span className="muted small">{l.plays} started · {l.finished} finished</span>
            </div>
            <div className="row">
              <button
                type="button"
                className="btn btn-small"
                onClick={() => navigator.clipboard?.writeText(mockLink(l.token)).then(() => { setCopied(l.token); window.setTimeout(() => setCopied(""), 1500); })}
              >
                {copied === l.token ? "Copied" : "Copy"}
              </button>
              <a className="btn btn-small" href={`/mock/${l.token}`} target="_blank" rel="noreferrer">Open</a>
              <button type="button" className="btn btn-small" disabled={busy} onClick={() => act(() => adminUpdateMockLink({ token: l.token, listed: !l.listed }))}>
                {l.listed ? "Take off students' page" : "Show on students' page"}
              </button>
              <button type="button" className="btn btn-small" disabled={busy} onClick={() => act(() => adminUpdateMockLink({ token: l.token, closed: !l.closed }))}>
                {l.closed ? "Reopen" : "Close to new tries"}
              </button>
            </div>
          </div>
        ))}
        {test.ready ? (
          <form
            className="row"
            onSubmit={(e) => {
              e.preventDefault();
              act(() => adminCreateMockLink({ testId: test.id, label: label.trim(), listed })).then(() => setLabel(""));
            }}
          >
            <input type="text" placeholder="Label, e.g. Instagram or Lincoln High" maxLength={80} value={label} onChange={(e) => setLabel(e.target.value)} style={{ maxWidth: 300 }} />
            <label className="radio">
              <input type="checkbox" checked={listed} onChange={(e) => setListed(e.target.checked)} /> Show on every student's practice tests page
            </label>
            <button type="submit" className="btn btn-primary" disabled={busy}>Make a public link</button>
          </form>
        ) : (
          <p className="muted small">Build all six modules to make links.</p>
        )}
      </div>
      {error && <p className="error">{error}</p>}
      <div>
        {!confirm ? (
          <button type="button" className="btn btn-small btn-danger" onClick={() => setConfirm(true)}>Delete test</button>
        ) : (
          <div className="confirm-delete">
            <p>Delete <b>{test.title}</b>, its links and everyone's results on it? This can't be undone.</p>
            <div className="row">
              <button
                type="button"
                className="btn btn-danger-solid"
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    await adminDeleteMock({ testId: test.id });
                    onDeleted();
                  } catch (e) {
                    setError((e as Error).message);
                    setBusy(false);
                  }
                }}
              >
                Delete for good
              </button>
              <button type="button" className="btn" onClick={() => setConfirm(false)}>Keep it</button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

/** Admin only: build SAT and PSAT mock tests with Claude and share them with public links. */
export default function AdminMocks() {
  const [tests, setTests] = useState<AdminMock[] | null>(null);
  const [exams, setExams] = useState<MockLayout[]>([]);
  const [exam, setExam] = useState<MockExam>("sat");
  const [title, setTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    adminListMocks({})
      .then((r) => {
        setTests(r.tests);
        setExams(r.exams);
      })
      .catch((e) => setError((e as Error).message || "The tests didn't load."));
  }, []);

  const replace = useCallback((t: AdminMock) => setTests((ts) => (ts ?? []).map((x) => (x.id === t.id ? t : x))), []);

  return (
    <>
      <TopBar />
      <main className="page">
        <div className="row spread">
          <div>
            <div className="eyebrow">Admin</div>
            <h1>SAT and PSAT mock tests</h1>
          </div>
          <Link to="/practice-tests">Students' page →</Link>
        </div>
        <p className="muted" style={{ maxWidth: 760 }}>
          Each test follows the digital test: Reading and Writing (2 modules of 27 questions, 32 minutes each), a 10-minute break, then Math (2
          modules of 22 questions, 35 minutes each). Module 2 of each section comes in an easier and a harder version, picked by how the student did
          on module 1, so a test has six modules. Claude writes original questions to the published domain and skill shares; math answers are
          checked by SymPy and every other answer by a second Claude without the key.
        </p>
        <form
          className="create-form"
          onSubmit={async (e) => {
            e.preventDefault();
            setBusy(true);
            setError("");
            try {
              const t = await adminCreateMock({ exam, title: title.trim() });
              setTests((ts) => [t, ...(ts ?? [])]);
              setTitle("");
            } catch (err) {
              setError((err as Error).message);
            } finally {
              setBusy(false);
            }
          }}
        >
          <div>
            <label htmlFor="mock-exam">Test</label>
            <select id="mock-exam" value={exam} onChange={(e) => setExam(e.target.value as MockExam)}>
              {(exams.length ? exams : [{ exam: "sat", examName: "SAT" }, { exam: "psat", examName: "PSAT/NMSQT and PSAT 10" }]).map((x) => (
                <option key={x.exam} value={x.exam}>{x.examName}</option>
              ))}
            </select>
          </div>
          <div style={{ flexGrow: 1 }}>
            <label htmlFor="mock-title">Name</label>
            <input id="mock-title" type="text" maxLength={80} placeholder={exam === "sat" ? "SAT Practice Test 1" : "PSAT Practice Test 1"} value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <button className="btn btn-primary" type="submit" disabled={busy}>Create test</button>
        </form>
        {error && <p className="error">{error}</p>}
        {!tests && !error && <span className="spinner" />}
        {tests?.length === 0 && <p className="muted">No tests yet. Create one, then build its modules.</p>}
        {tests?.map((t) => (
          <TestPanel key={t.id} test={t} onChange={replace} onDeleted={() => setTests((ts) => (ts ?? []).filter((x) => x.id !== t.id))} />
        ))}
      </main>
    </>
  );
}
