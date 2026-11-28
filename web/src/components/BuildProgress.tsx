import { useEffect, useRef, useState } from "react";
import type { DeckProgress } from "../lib/db";
import { formatClock } from "../lib/pace";

/** The progress panel shown while the server builds the deck. `progress` is null until its first update. */
export default function BuildProgress({ progress, count, pdf, math, cutOff, adding = false }: {
  progress: DeckProgress | null;
  count: number;
  pdf: boolean;
  math: boolean;
  cutOff: boolean;
  /** Adding questions to a deck that already exists, rather than building a new one. */
  adding?: boolean;
}) {
  const [elapsed, setElapsed] = useState(0);
  const card = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const start = Date.now();
    const t = setInterval(() => setElapsed((Date.now() - start) / 1000), 1000);
    return () => clearInterval(t);
  }, []);
  // On a phone the Generate button is far down the page; bring the card into view so it's clear something started.
  useEffect(() => {
    const el = card.current;
    if (!el) return;
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView({ behavior: still ? "auto" : "smooth", block: "center" });
    el.focus({ preventScroll: true });
  }, []);
  const total = progress?.total || count;
  const written = progress?.written ?? 0;
  const checked = progress?.checked ?? 0;
  const fixing = progress?.fixing ?? 0;
  // Parts of a big deck run side by side, so one can be checking while others are still writing.
  const stage = !progress
    ? pdf ? "reading" : "writing"
    : progress.stage === "reading" ? "reading"
    : written < total ? "writing"
    : fixing > 0 ? "fixing"
    : progress.stage;
  const doing = {
    reading: "Reading your PDF",
    writing: written === 0 ? `Planning the ${adding ? "questions" : "deck"}. Claude thinks it through first, so the count starts after a short wait` : `Writing question ${written + 1}`,
    checking: math ? "Checking every answer with a math engine" : "Checking every answer",
    fixing: `Rewriting ${fixing === 1 ? "1 question" : `${fixing} questions`} that didn't check out`,
    saving: adding ? "Adding them to your deck" : "Saving your deck",
    done: adding ? "Showing the new questions" : "Opening your deck",
    failed: "",
  }[stage];
  // Stages with no count to show: the stripes keep moving so the card never looks stuck.
  const waiting = stage !== "writing" || written === 0;
  return (
    <div ref={card} tabIndex={-1} className="panel stack build" aria-live="polite">
      <div className="row spread">
        <h2 className="row" style={{ gap: 10 }}>
          <span className="spinner" /> {adding ? "Writing more questions" : "Building your deck"}
        </h2>
        <span className="muted small mono">{formatClock(elapsed)}</span>
      </div>
      <p className="note">
        This runs in the background and takes a while: {count > 20 ? "big decks can take several minutes" : "usually a minute or two"}.{" "}
        {adding
          ? "You can leave this page; the questions still get added to this deck."
          : "You can leave this page; the deck still gets finished and shows up under My decks."}
      </p>
      <div>
        <div
          className={`progress${waiting && stage !== "saving" ? " waiting" : ""}`}
          role="progressbar"
          aria-label="Questions written"
          aria-valuemin={0}
          aria-valuemax={total}
          aria-valuenow={written}
        >
          <i style={{ width: `${(written / total) * 100}%` }} />
        </div>
        <div className="row spread" style={{ marginTop: 8 }}>
          <strong>
            {written} of {total} questions written
          </strong>
          {checked > 0 && <span className="muted small">{checked} of {total} checked</span>}
        </div>
        <p className="muted small" style={{ margin: "4px 0 0" }}>
          {doing}…
        </p>
        {cutOff && (
          <p className="muted small" style={{ margin: "4px 0 0" }}>
            {adding
              ? "The connection dropped for a moment, but the questions are still being written. This page will show them when they're done."
              : "The connection dropped for a moment, but your deck is still being built. This page will open it when it's done."}
          </p>
        )}
      </div>
    </div>
  );
}
