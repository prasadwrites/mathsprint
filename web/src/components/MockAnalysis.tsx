import { useState } from "react";
import Figure from "./Figure";
import { Chip } from "./TopBar";
import { Passage } from "./MockModule";
import { STAGE_NAMES, type MockAnalysis as Analysis, type MockResult, type Tally } from "../lib/mock";

const SECTION = { rw: "Reading and Writing", math: "Math" } as const;

function Bar({ t }: { t: Tally }) {
  const tone = t.pct >= 80 ? "good" : t.pct < 60 ? "weak" : "mid";
  return (
    <div className="mock-bar-row">
      <span className="mock-bar-name">{t.name}</span>
      <span className="bar" aria-hidden="true">
        <span className={`mock-bar-fill ${tone}`} style={{ width: `${Math.max(2, t.pct)}%` }} />
      </span>
      <span className="mono mock-bar-num">
        {t.pct}% <span className="muted">({t.right}/{t.total})</span>
      </span>
    </div>
  );
}

/** Strong and weak areas: accuracy by section, domain and skill. For signed-in students only. */
export function MockAnalysisView({ analysis }: { analysis: Analysis }) {
  const [all, setAll] = useState(false);
  if (!analysis.questions) return <p className="muted">Finish a practice test to see your strong and weak areas.</p>;
  const bySection = (s: string) => analysis.domains.filter((d) => d.section === s).sort((a, b) => a.name.localeCompare(b.name));
  return (
    <div className="stack">
      <div className="mock-sw">
        <div className="mock-sw-col good">
          <h3>Strong areas</h3>
          {analysis.strong.length ? (
            <ul>{analysis.strong.map((s) => <li key={s.name}><b>{s.name}</b> <span className="muted">· {s.pct}% right</span></li>)}</ul>
          ) : (
            <p className="muted small">No skill at 80% or better yet (with at least 3 questions).</p>
          )}
        </div>
        <div className="mock-sw-col weak">
          <h3>Work on these</h3>
          {analysis.weak.length ? (
            <ul>{analysis.weak.map((s) => <li key={s.name}><b>{s.name}</b> <span className="muted">· {s.pct}% right · {s.domain}</span></li>)}</ul>
          ) : (
            <p className="muted small">No skill under 60% (with at least 3 questions). Nice.</p>
          )}
        </div>
      </div>
      {(["rw", "math"] as const).map((s) =>
        bySection(s).length ? (
          <div key={s} className="stack" style={{ gap: 8 }}>
            <h3>{SECTION[s]} by domain</h3>
            {bySection(s).map((d) => <Bar key={d.name} t={d} />)}
          </div>
        ) : null,
      )}
      <div className="stack" style={{ gap: 8 }}>
        <div className="row spread">
          <h3>Every skill, weakest first</h3>
          <button type="button" className="btn-link" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show all ${analysis.skills.length}`}</button>
        </div>
        {(all ? analysis.skills : analysis.skills.slice(0, 6)).map((d) => <Bar key={d.name} t={d} />)}
      </div>
      {analysis.difficulty.length > 0 && (
        <p className="muted small">
          By difficulty: {analysis.difficulty.map((d) => `${d.name} ${Math.round((100 * d.right) / d.total)}%`).join(" · ")}
        </p>
      )}
    </div>
  );
}

/** The score anyone sees after a test. */
export function MockScore({ result, examName }: { result: MockResult; examName: string }) {
  const [lo, hi] = result.totalRange;
  const pos = ((result.scores.total - lo) / (hi - lo)) * 100;
  return (
    <div className="stack">
      <div className="panel mock-score">
        <div>
          <div className="eyebrow">Estimated {examName} score</div>
          <div className="mock-total mono">{result.scores.total}</div>
          <div className="muted small">on a scale of {lo} to {hi}</div>
          <div className="mock-scale" aria-hidden="true">
            <span style={{ left: `${pos}%` }} />
          </div>
        </div>
        <div className="mock-sections">
          {(["rw", "math"] as const).map((s) => (
            <div key={s}>
              <div className="eyebrow">{SECTION[s]}</div>
              <div className="mock-section-score mono">{result.scores[s]}</div>
              <div className="muted small">
                {result.sectionRange[0]} to {result.sectionRange[1]} · module 2 {result.route[s] ?? "easier"}
              </div>
            </div>
          ))}
        </div>
      </div>
      <div className="kv">
        {result.modules.map((m) => (
          <div key={m.stage}>
            <span>{STAGE_NAMES[m.stage as keyof typeof STAGE_NAMES]}</span>
            <b className="mono">{m.right}/{m.total}</b>
          </div>
        ))}
      </div>
    </div>
  );
}

/** Every question with the student's answer, the right answer and why. */
export function MockReview({ result }: { result: MockResult }) {
  const [filter, setFilter] = useState<"wrong" | "all">("wrong");
  const items = (result.review ?? []).filter((q) => filter === "all" || !q.correct);
  return (
    <section className="panel">
      <div className="row spread">
        <h2>Answers and explanations</h2>
        <div className="seg" role="group" aria-label="Show">
          <button type="button" aria-pressed={filter === "wrong"} onClick={() => setFilter("wrong")}>Missed</button>
          <button type="button" aria-pressed={filter === "all"} onClick={() => setFilter("all")}>All</button>
        </div>
      </div>
      {!items.length && <p className="muted" style={{ marginTop: 12 }}>Nothing missed. Every answer was right.</p>}
      {items.map((q) => (
        <details className="review-item" key={`${q.stage}-${q.number}`}>
          <summary className="review-head">
            <span>
              <b>{STAGE_NAMES[q.stage as keyof typeof STAGE_NAMES]}, question {q.number}</b>
              <span className="muted small"> · {q.skill}</span>
            </span>
            {q.correct ? <Chip tone="good">Right</Chip> : q.answer ? <Chip tone="miss">Missed</Chip> : <Chip>Skipped</Chip>}
          </summary>
          {q.passage && <Passage text={q.passage} />}
          {q.figure && <Figure figure={q.figure} small />}
          <p><b>{q.prompt}</b> {q.math && <span className="mono">{q.math}</span>}</p>
          {q.type === "choice" && (
            <ol type="A" className="mock-review-choices">
              {q.choices.map((c) => (
                <li key={c} className={c === q.answerDisplay ? "right" : c === q.answer ? "wrong" : ""}>{c}</li>
              ))}
            </ol>
          )}
          <div className="ans">
            <span className="muted">Your answer</span>
            <b>{q.answer || "–"}</b>
            <span className="muted">Correct answer</span>
            <b>{q.answerDisplay}</b>
          </div>
          <ol className="steps">
            {q.steps.map((s, k) => (
              <li key={k}>
                {s.description} {s.expression && <span className="mono">{s.expression}</span>}
              </li>
            ))}
          </ol>
        </details>
      ))}
    </section>
  );
}
