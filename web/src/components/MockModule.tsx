import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import Figure from "./Figure";
import { formatClock } from "../lib/pace";
import type { MockQuestion } from "../lib/mock";

const LETTERS = ["A", "B", "C", "D", "E", "F"];

type Saved = { answers: Record<string, string>; marked: number[]; crossed: Record<string, string[]>; times: number[] };

function load(key: string, n: number): Saved {
  try {
    const v = JSON.parse(localStorage.getItem(key) || "{}");
    return {
      answers: v.answers && typeof v.answers === "object" ? v.answers : {},
      marked: Array.isArray(v.marked) ? v.marked : [],
      crossed: v.crossed && typeof v.crossed === "object" ? v.crossed : {},
      times: Array.from({ length: n }, (_, i) => (Array.isArray(v.times) && typeof v.times[i] === "number" ? v.times[i] : 0)),
    };
  } catch {
    return { answers: {}, marked: [], crossed: {}, times: Array(n).fill(0) };
  }
}

/** A passage as written by Claude: paragraphs, "• " notes as a list, and " | " lines as a table (first row headings). */
export function Passage({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks: { kind: "p" | "ul" | "table"; lines: string[] }[] = [];
  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      blocks.push({ kind: "p", lines: [] });
      continue;
    }
    const kind = line.startsWith("•") ? "ul" : line.includes(" | ") ? "table" : "p";
    const last = blocks[blocks.length - 1];
    if (last && last.kind === kind && (kind !== "p" || last.lines.length)) last.lines.push(line);
    else blocks.push({ kind, lines: [line] });
  }
  return (
    <div className="mock-passage">
      {blocks.map((b, i) =>
        !b.lines.length ? null : b.kind === "ul" ? (
          <ul key={i}>
            {b.lines.map((l, k) => (
              <li key={k}>{l.replace(/^•\s*/, "")}</li>
            ))}
          </ul>
        ) : b.kind === "table" ? (
          <div className="mock-table-wrap" key={i}>
            <table className="mock-table">
              <thead>
                <tr>{b.lines[0].split("|").map((c, k) => <th key={k}>{c.trim()}</th>)}</tr>
              </thead>
              <tbody>
                {b.lines.slice(1).map((l, r) => (
                  <tr key={r}>{l.split("|").map((c, k) => <td key={k}>{c.trim()}</td>)}</tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          b.lines.map((l, k) => <p key={`${i}-${k}`} className={/^Text [12]$/.test(l) ? "mock-text-label" : undefined}>{l}</p>)
        ),
      )}
    </div>
  );
}

/** The math reference sheet: standard formulas, written out by us. */
function ReferenceSheet({ onClose }: { onClose: () => void }) {
  return (
    <div className="panel mock-reference" role="dialog" aria-label="Reference sheet">
      <div className="row spread">
        <h3>Reference</h3>
        <button type="button" className="btn btn-small" onClick={onClose}>Close</button>
      </div>
      <ul>
        <li>Circle: A = πr², C = 2πr</li>
        <li>Rectangle: A = ℓw</li>
        <li>Triangle: A = ½bh</li>
        <li>Pythagorean theorem: c² = a² + b²</li>
        <li>Special right triangles: 30°-60°-90° sides x, x√3, 2x; 45°-45°-90° sides s, s, s√2</li>
        <li>Rectangular prism: V = ℓwh</li>
        <li>Cylinder: V = πr²h</li>
        <li>Sphere: V = (4/3)πr³</li>
        <li>Cone: V = (1/3)πr²h</li>
        <li>Pyramid: V = (1/3)ℓwh</li>
        <li>A circle has 360 degrees of arc, or 2π radians.</li>
        <li>The angles of a triangle add up to 180°.</li>
      </ul>
    </div>
  );
}

/** One timed module of a mock test, laid out like the digital test: passage beside the question, a question menu,
 * mark for review, answer elimination, a calculator and reference sheet in Math, and a check-your-work page. */
export default function MockModule({
  storeKey,
  title,
  section,
  questions,
  remainingSec,
  send,
  tools,
}: {
  storeKey: string;
  title: string;
  section: "rw" | "math";
  questions: MockQuestion[];
  remainingSec: number;
  send: (answers: Record<string, string>, times: number[]) => Promise<void>;
  /** Extra buttons for the header, before the calculator (the "Save progress" button). */
  tools?: ReactNode;
}) {
  const N = questions.length;
  const [saved, setSaved] = useState<Saved>(() => load(storeKey, N));
  const [i, setI] = useState(0); // N means the check-your-work page
  const [menu, setMenu] = useState(false);
  const [crossing, setCrossing] = useState(false);
  const [hideClock, setHideClock] = useState(false);
  const [reference, setReference] = useState(false);
  const [now, setNow] = useState(Date.now());
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const deadline = useRef(Date.now() + remainingSec * 1000);
  const savedRef = useRef(saved);
  savedRef.current = saved;
  const iRef = useRef(i);
  iRef.current = i;
  const sent = useRef(false);

  const update = useCallback(
    (next: Saved) => {
      setSaved(next);
      try {
        localStorage.setItem(storeKey, JSON.stringify(next));
      } catch {
        /* storage blocked: answers still go with the hand-in */
      }
    },
    [storeKey],
  );

  const submit = useCallback(async () => {
    if (sent.current) return;
    sent.current = true;
    setSending(true);
    setError("");
    try {
      await send(savedRef.current.answers, savedRef.current.times);
    } catch (e) {
      sent.current = false;
      setSending(false);
      setError((e as Error).message || "Your answers didn't send. Check your connection and try again.");
    }
  }, [send]);

  useEffect(() => {
    let last = Date.now();
    const t = window.setInterval(() => {
      const n = Date.now();
      setNow(n);
      const k = iRef.current;
      if (k < N && document.visibilityState === "visible" && !sent.current) {
        const times = [...savedRef.current.times];
        times[k] += Math.min(n - last, 5000) / 1000;
        savedRef.current = { ...savedRef.current, times };
      }
      last = n;
    }, 500);
    return () => window.clearInterval(t);
  }, [N]);
  useEffect(() => {
    if (now >= deadline.current) submit();
  }, [now, submit]);

  const left = Math.max(0, (deadline.current - now) / 1000);
  const answered = (k: number) => !!(saved.answers[k] ?? "").trim();
  const isMarked = (k: number) => saved.marked.includes(k);
  const q = i < N ? questions[i] : null;
  const answer = q ? saved.answers[i] ?? "" : "";
  const crossed = q ? saved.crossed[i] ?? [] : [];

  const setAnswer = (value: string) => update({ ...savedRef.current, answers: { ...savedRef.current.answers, [i]: value } });
  const toggleMark = () =>
    update({ ...savedRef.current, marked: isMarked(i) ? saved.marked.filter((k) => k !== i) : [...saved.marked, i] });
  const toggleCross = (c: string) => {
    const now = crossed.includes(c) ? crossed.filter((x) => x !== c) : [...crossed, c];
    const answers = { ...savedRef.current.answers };
    if (answers[i] === c && !crossed.includes(c)) delete answers[i];
    update({ ...savedRef.current, answers, crossed: { ...savedRef.current.crossed, [i]: now } });
  };

  const grid = (onPick: (k: number) => void) => (
    <div className="mock-grid" role="list">
      {questions.map((_, k) => (
        <button
          key={k}
          type="button"
          role="listitem"
          className={`${answered(k) ? "answered" : ""} ${isMarked(k) ? "marked" : ""}`}
          aria-current={k === i ? "step" : undefined}
          aria-label={`Question ${k + 1}${answered(k) ? ", answered" : ", unanswered"}${isMarked(k) ? ", marked for review" : ""}`}
          onClick={() => onPick(k)}
        >
          {k + 1}
        </button>
      ))}
    </div>
  );
  const legend = (
    <div className="legend">
      <span><span className="mock-key answered" /> Answered</span>
      <span><span className="mock-key" /> Unanswered</span>
      <span><span className="mock-key marked" /> For review</span>
    </div>
  );

  return (
    <div className="mock-shell">
      <header className="mock-head">
        <div className="mock-head-title">
          <b>{title}</b>
          <button type="button" className="btn-link small" onClick={() => setHideClock(!hideClock)}>
            {hideClock ? "Show clock" : "Hide clock"}
          </button>
        </div>
        <div className={`mock-clock mono ${left < 300 ? "low" : ""}`} role="timer" aria-live={left < 300 ? "polite" : "off"}>
          {hideClock && left >= 300 ? "––:––" : formatClock(left)}
        </div>
        <div className="mock-tools">
          {tools}
          {section === "math" && (
            <>
              <button
                type="button"
                className="btn btn-small"
                onClick={() => window.open("https://www.desmos.com/calculator", "mockcalc", "width=520,height=720")}
              >
                Calculator
              </button>
              <button type="button" className="btn btn-small" aria-pressed={reference} onClick={() => setReference(!reference)}>
                Reference
              </button>
            </>
          )}
        </div>
      </header>
      {reference && <ReferenceSheet onClose={() => setReference(false)} />}

      {q ? (
        <div className={`mock-body ${q.passage ? "split" : ""}`}>
          {q.passage && (
            <section className="panel mock-left" aria-label="Passage">
              <Passage text={q.passage} />
            </section>
          )}
          <section className="panel mock-right" aria-label={`Question ${i + 1}`}>
            <div className="mock-qbar">
              <span className="mock-qnum">{i + 1}</span>
              <button type="button" className={`btn btn-small mock-mark ${isMarked(i) ? "on" : ""}`} aria-pressed={isMarked(i)} onClick={toggleMark}>
                {isMarked(i) ? "★ Marked for review" : "☆ Mark for review"}
              </button>
              {q.type === "choice" && (
                <button type="button" className="btn btn-small" aria-pressed={crossing} onClick={() => setCrossing(!crossing)} title="Cross out answer choices">
                  <s>ABC</s>
                </button>
              )}
            </div>
            {q.figure && <Figure figure={q.figure} />}
            <div className="mock-prompt">{q.prompt}</div>
            {q.math && <div className="qmath">{q.math}</div>}
            {q.type === "choice" ? (
              <div className="mock-choices" role="radiogroup" aria-label="Answer choices">
                {q.choices.map((c, k) => (
                  <div key={c} className="mock-choice-row">
                    <button
                      type="button"
                      role="radio"
                      aria-checked={answer === c}
                      className={`mock-choice ${crossed.includes(c) ? "crossed" : ""}`}
                      onClick={() => !crossed.includes(c) && setAnswer(c)}
                    >
                      <span className="mock-letter">{LETTERS[k]}</span>
                      <span>{c}</span>
                    </button>
                    {crossing && (
                      <button type="button" className="btn-link small" onClick={() => toggleCross(c)}>
                        {crossed.includes(c) ? "Undo" : <s>{LETTERS[k]}</s>}
                      </button>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="stack" style={{ gap: 6 }}>
                <label htmlFor="mock-spr">Your answer</label>
                <div className="answer-wrap" style={{ maxWidth: 260 }}>
                  <input
                    id="mock-spr"
                    className="answer-input"
                    type="text"
                    inputMode="text"
                    autoComplete="off"
                    maxLength={q.pair ? 20 : 7}
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                  />
                </div>
                <p className="muted small">
                  {q.pair ? "Enter a point as (x, y)." : "Enter one number: an integer, a decimal like 3.5, or a fraction like 7/2. Negative numbers are fine."}
                  {answer.trim() && <> Answer preview: <b className="mono">{answer.trim()}</b></>}
                </p>
              </div>
            )}
          </section>
        </div>
      ) : (
        <section className="panel stack mock-check">
          <h2>Check your work</h2>
          <p className="muted">
            On test day you can't move on to the next module until time runs out or you submit. Go back to any question, or submit when you're
            ready. {N - questions.filter((_, k) => answered(k)).length > 0 && <b>{N - questions.filter((_, k) => answered(k)).length} unanswered.</b>}
          </p>
          {legend}
          {grid((k) => setI(k))}
          <div>
            <button type="button" className="btn btn-primary btn-big" disabled={sending} onClick={submit}>
              {sending ? "Submitting…" : "Submit this module"}
            </button>
          </div>
        </section>
      )}

      {menu && (
        <div className="panel mock-menu" role="dialog" aria-label="Questions">
          <div className="row spread">
            <b>{title}</b>
            <button type="button" className="btn btn-small" onClick={() => setMenu(false)}>Close</button>
          </div>
          {legend}
          {grid((k) => {
            setI(k);
            setMenu(false);
          })}
          <button type="button" className="btn-link" onClick={() => { setI(N); setMenu(false); }}>Go to review page</button>
        </div>
      )}

      {error && <p className="error">{error}</p>}
      <footer className="mock-foot">
        <button type="button" className="btn mock-menu-btn" onClick={() => setMenu(!menu)} aria-expanded={menu}>
          {i < N ? `Question ${i + 1} of ${N}` : "Review"} ▴
        </button>
        <div className="row">
          <button type="button" className="btn" disabled={i === 0} onClick={() => setI(i - 1)}>Back</button>
          {i < N && (
            <button type="button" className="btn btn-primary" onClick={() => setI(i + 1)}>
              Next
            </button>
          )}
        </div>
      </footer>
    </div>
  );
}
