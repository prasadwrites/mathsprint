import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useIsAdmin } from "../App";
import TopBar from "../components/TopBar";
import { MockAnalysisView } from "../components/MockAnalysis";
import { STAGE_NAMES, TRADEMARK_NOTE, myMockTests, type MockExam, type MyMockRow, type MyMocks } from "../lib/mock";

const fmtDate = (ms?: number) => (ms ? new Date(ms).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "");

/** Total scores over time for one exam: a single line, every point labeled with its score. */
function ScoreChart({ rows, range }: { rows: MyMockRow[]; range: [number, number] }) {
  const W = 640, H = 220, L = 44, R = 16, T = 20, B = 30;
  const [lo, hi] = range;
  const x = (i: number) => (rows.length === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (rows.length - 1));
  const y = (v: number) => T + ((hi - v) * (H - T - B)) / (hi - lo);
  const ticks = [lo, lo + (hi - lo) / 2, hi];
  const [hover, setHover] = useState<number | null>(null);
  return (
    <figure className="mock-chart" style={{ margin: 0 }}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Total scores: ${rows.map((r) => `${fmtDate(r.completedAt)} ${r.scores?.total}`).join(", ")}`}>
        {ticks.map((v) => (
          <g key={v}>
            <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="mock-chart-grid" />
            <text x={L - 8} y={y(v) + 4} textAnchor="end" className="mock-chart-axis">{v}</text>
          </g>
        ))}
        <polyline points={rows.map((r, i) => `${x(i)},${y(r.scores!.total)}`).join(" ")} className="mock-chart-line" />
        {rows.map((r, i) => (
          <g key={r.attempt} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
            <circle cx={x(i)} cy={y(r.scores!.total)} r={14} fill="transparent" />
            <circle cx={x(i)} cy={y(r.scores!.total)} r={5} className="mock-chart-dot" />
            {(rows.length <= 8 || i === rows.length - 1 || hover === i) && (
              <text x={x(i)} y={y(r.scores!.total) - 10} textAnchor="middle" className="mock-chart-label">{r.scores!.total}</text>
            )}
            <text x={x(i)} y={H - 8} textAnchor="middle" className="mock-chart-axis">{rows.length <= 8 || hover === i ? fmtDate(r.completedAt).replace(/, \d{4}$/, "") : ""}</text>
            {hover === i && <title>{`${r.title}: ${r.scores!.total} (R&W ${r.scores!.rw}, Math ${r.scores!.math})`}</title>}
          </g>
        ))}
      </svg>
    </figure>
  );
}

/** A signed-in student's SAT and PSAT practice: tests to take, scores over time, and strong and weak areas. */
export default function PracticeTests() {
  const admin = useIsAdmin();
  const [data, setData] = useState<MyMocks | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    myMockTests({}).then(setData).catch((e) => setError((e as Error).message || "Your practice tests didn't load. Refresh to try again."));
  }, []);

  const exams = useMemo(() => [...new Set((data?.finished ?? []).map((r) => r.exam))] as MockExam[], [data]);
  const [exam, setExam] = useState<MockExam | null>(null);
  const shown = exam && exams.includes(exam) ? exam : exams[exams.length - 1] ?? null;
  const rows = (data?.finished ?? []).filter((r) => r.exam === shown && r.scores);
  const first = rows[0]?.scores?.total;
  const last = rows[rows.length - 1]?.scores?.total;
  const best = rows.length ? Math.max(...rows.map((r) => r.scores!.total)) : null;
  const going = new Map((data?.inProgress ?? []).map((r) => [r.token, r]));

  return (
    <>
      <TopBar />
      <main className="page">
        <div className="row spread">
          <div>
            <div className="eyebrow">Free on every plan</div>
            <h1>SAT and PSAT practice tests</h1>
          </div>
          {admin && <Link className="btn" to="/admin/mock-tests">Manage tests</Link>}
        </div>
        {error && <p className="error">{error}</p>}
        {!data && !error && <span className="spinner" />}
        {data && (
          <>
            <section className="stack">
              <h2>Take a test</h2>
              {!data.available.length && !data.inProgress.length && <p className="muted">No practice tests are open right now. Check back soon.</p>}
              <div className="decks">
                {data.available.map((a) => {
                  const g = going.get(a.token);
                  return (
                    <div className="panel deck-card" key={a.token}>
                      <div className="eyebrow">{a.examName}</div>
                      <h3>{a.title}</h3>
                      <p className="muted small">
                        {data.layouts[a.exam].totalQuestions} questions · {Math.floor(data.layouts[a.exam].totalMinutes / 60)} h {data.layouts[a.exam].totalMinutes % 60} min · adaptive
                      </p>
                      <Link className="btn btn-primary" to={g ? `/mock/${a.token}?a=${g.attempt}` : `/mock/${a.token}`}>
                        {g ? `Continue (${STAGE_NAMES[g.stage as keyof typeof STAGE_NAMES] ?? "in progress"})` : "Start"}
                      </Link>
                    </div>
                  );
                })}
                {data.inProgress.filter((g) => !data.available.some((a) => a.token === g.token)).map((g) => (
                  <div className="panel deck-card" key={g.attempt}>
                    <div className="eyebrow">{g.examName} · in progress</div>
                    <h3>{g.title}</h3>
                    <Link className="btn btn-primary" to={`/mock/${g.token}?a=${g.attempt}`}>Continue</Link>
                  </div>
                ))}
              </div>
            </section>

            <section className="panel stack">
              <div className="row spread">
                <h2>Your scores</h2>
                {exams.length > 1 && (
                  <div className="seg" role="group" aria-label="Exam">
                    {exams.map((e) => (
                      <button key={e} type="button" aria-pressed={shown === e} onClick={() => setExam(e)}>{data.layouts[e].examName}</button>
                    ))}
                  </div>
                )}
              </div>
              {!rows.length ? (
                <p className="muted">Finish a practice test and your scores show up here, test after test.</p>
              ) : (
                <>
                  <div className="kv">
                    <div><span>Latest</span><b className="mono">{last}</b></div>
                    <div><span>Best</span><b className="mono">{best}</b></div>
                    <div><span>Since your first</span><b className="mono">{rows.length > 1 ? `${last! - first! >= 0 ? "+" : ""}${last! - first!}` : "–"}</b></div>
                    <div><span>Tests</span><b className="mono">{rows.length}</b></div>
                  </div>
                  <ScoreChart rows={rows} range={data.layouts[shown!].totalRange} />
                  <table className="mock-history">
                    <thead>
                      <tr><th>Date</th><th>Test</th><th>Total</th><th>R&amp;W</th><th>Math</th><th /></tr>
                    </thead>
                    <tbody>
                      {[...rows].reverse().map((r) => (
                        <tr key={r.attempt}>
                          <td>{fmtDate(r.completedAt)}</td>
                          <td>{r.title}</td>
                          <td className="mono"><b>{r.scores!.total}</b></td>
                          <td className="mono">{r.scores!.rw}</td>
                          <td className="mono">{r.scores!.math}</td>
                          <td><Link to={`/mock/${r.token}?a=${r.attempt}`}>Review</Link></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </section>

            <section className="panel stack">
              <h2>Strong and weak areas</h2>
              <p className="muted small" style={{ marginTop: -8 }}>From every question in every practice test you've finished.</p>
              <MockAnalysisView analysis={data.analysis} />
            </section>
          </>
        )}
        <p className="muted small">{TRADEMARK_NOTE}</p>
      </main>
    </>
  );
}
