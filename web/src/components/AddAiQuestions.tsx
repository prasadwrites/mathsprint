import { useEffect, useRef, useState } from "react";
import { useAccount, useIsAdmin } from "../App";
import BuildProgress from "./BuildProgress";
import { Icon } from "./TopBar";
import { type DeckProgress, addAiQuestions, clearDeckProgress, newProgressId, watchDeckProgress } from "../lib/db";
import { isMath, subjectOf } from "../lib/subjects";
import type { Deck } from "../lib/types";

// The most questions a deck can hold (editing.MAX_QUESTIONS on the server).
const DECK_MAX = 200;
const MAX_PDF_MB = 10;

/** The owner has Claude write a batch of extra questions for the deck, with the settings it was made with. They're
 * checked like a new deck's and added to its end. It's the same deck, so it doesn't use up one of the plan's decks. */
export default function AddAiQuestions({ deck, have, onAdded }: { deck: Deck; have: number; onAdded: (added: number, dropped: number) => void }) {
  const { account } = useAccount();
  const admin = useIsAdmin();
  const most = admin ? DECK_MAX : Math.min(DECK_MAX, account?.maxQuestions ?? 20);
  const left = Math.max(0, most - have);
  const [open, setOpen] = useState(false);
  const [count, setCount] = useState(10);
  const [pdf, setPdf] = useState<{ name: string; data: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState<DeckProgress | null>(null);
  const [cutOff, setCutOff] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const here = useRef(true);
  useEffect(() => {
    here.current = true;
    return () => void (here.current = false);
  }, []);
  const suspended = account?.status === "suspended";
  const subject = subjectOf(deck);
  const n = Math.max(1, Math.min(left, count || 1));

  const settings = [
    deck.certExam ? "Same teacher exam content" : subject,
    deck.level,
    deck.difficulty === "Mixed" ? "Mixed difficulty" : `${deck.difficulty} difficulty`,
    deck.choicesOnly && "Multiple choice only",
  ].filter(Boolean) as string[];

  const pickPdf = (file: File | undefined) => {
    setError("");
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) return setError("That file isn't a PDF.");
    if (file.size > MAX_PDF_MB * 1024 * 1024) return setError(`That PDF is too large. Upload one under ${MAX_PDF_MB} MB.`);
    const reader = new FileReader();
    reader.onload = () => setPdf({ name: file.name, data: String(reader.result).split(",")[1] ?? "" });
    reader.onerror = () => setError("That file couldn't be read. Try another one.");
    reader.readAsDataURL(file);
  };

  // Like a deck build: the server reports progress to a record, which also says how it ended if the request is cut off.
  const submit = () => {
    setBusy(true);
    setError("");
    setDone("");
    setProgress(null);
    setCutOff(false);
    const progressId = newProgressId();
    let ended = false;
    let heard = false;
    let lost: Error | null = null;
    let giveUp: number | undefined;
    const finish = () => {
      ended = true;
      stop();
      window.clearTimeout(giveUp);
      clearDeckProgress(progressId);
      if (here.current) setBusy(false);
    };
    const succeed = (added: number, dropped: number) => {
      if (ended) return;
      finish();
      if (!here.current) return;
      setOpen(false);
      setPdf(null);
      setDone(
        `Added ${added} question${added === 1 ? "" : "s"}, every answer verified.` +
          (dropped > 0 ? ` ${dropped} more failed the answer check and ${dropped === 1 ? "was" : "were"} left out.` : ""),
      );
      onAdded(added, dropped);
    };
    const fail = (message: string) => {
      if (ended) return;
      finish();
      if (here.current) setError(message || "The questions couldn't be added. Try again.");
    };
    const waitForServer = () => {
      window.clearTimeout(giveUp);
      giveUp = window.setTimeout(() => fail(lost?.message || "The questions couldn't be added. Try again."), 4 * 60_000);
    };
    const stop = watchDeckProgress(progressId, (p) => {
      if (!p) return;
      heard = true;
      if (p.stage === "done") succeed(p.added ?? 0, p.dropped ?? 0);
      else if (p.stage === "failed") fail(p.error ?? "");
      else {
        setProgress(p);
        if (lost) waitForServer();
      }
    });
    addAiQuestions({ deckId: deck.id, count: n, progressId, ...(pdf && { pdf: pdf.data }) })
      .then((res) => succeed(res.added, res.dropped))
      .catch((e: Error) => {
        if (!heard) return fail(e.message);
        lost = e;
        window.setTimeout(() => !ended && here.current && setCutOff(true), 3000);
        waitForServer();
      });
  };

  if (busy) return <BuildProgress progress={progress} count={n} pdf={!!pdf} math={isMath(subject)} cutOff={cutOff} adding />;

  return (
    <div className="add-ai">
      {done && <p className="notice" role="status" style={{ display: "block" }}>{done}</p>}
      {!open ? (
        <button type="button" className="btn btn-small" disabled={left === 0 || suspended} onClick={() => { setOpen(true); setDone(""); setCount(Math.min(10, left)); }}>
          <Icon name="sparkle" size={14} /> Add questions with Claude
        </button>
      ) : (
        <div className="panel stack add-ai-form" role="group" aria-label="Add questions with Claude">
          <div>
            <h3>Add questions with Claude</h3>
            <p className="muted small" style={{ margin: "4px 0 0" }}>
              Claude writes new questions on <b>{deck.topic || deck.title}</b> with the settings this deck was made with, checks every answer
              the same way, and adds the ones that pass to the end of the deck. It doesn't use up one of your plan's decks.
            </p>
          </div>
          <div className="row" style={{ gap: 6 }}>
            {settings.map((s) => <span key={s} className="chip">{s}</span>)}
          </div>
          {deck.notes && <p className="muted small" style={{ margin: 0 }}>Your instructions: “{deck.notes}”</p>}
          <div className="row" style={{ gap: 10 }}>
            <label htmlFor="add-ai-count" style={{ margin: 0 }}>How many?</label>
            <input
              id="add-ai-count"
              type="number"
              min={1}
              max={left}
              value={count}
              onChange={(e) => setCount(Number(e.target.value))}
              style={{ width: 90 }}
            />
            <span className="muted small">up to {left} more ({most} per deck on your plan)</span>
          </div>
          {deck.sourcePdf && (
            <div className="stack" style={{ gap: 6 }}>
              <p className="muted small" style={{ margin: 0 }}>
                This deck was made from <b>{deck.sourcePdf}</b>. PDFs aren't kept, so upload it again to have the new questions follow it as closely
                as the first ones. Without it, Claude works from the deck's topic and current questions.
              </p>
              <div className="row" style={{ gap: 8 }}>
                <label className="btn btn-small" style={{ margin: 0 }}>
                  <Icon name="file" size={14} /> {pdf ? "Choose another PDF" : "Upload the PDF (optional)"}
                  <input type="file" accept="application/pdf,.pdf" hidden onChange={(e) => pickPdf(e.target.files?.[0])} />
                </label>
                {pdf && (
                  <>
                    <span className="small">{pdf.name}</span>
                    <button type="button" className="btn-link" onClick={() => setPdf(null)}>Remove</button>
                  </>
                )}
              </div>
            </div>
          )}
          <div className="row" style={{ gap: 8 }}>
            <button type="button" className="btn btn-primary btn-small" onClick={submit} disabled={left === 0}>
              Write {n} question{n === 1 ? "" : "s"}
            </button>
            <button type="button" className="btn btn-small" onClick={() => { setOpen(false); setError(""); }}>
              Cancel
            </button>
          </div>
        </div>
      )}
      {left === 0 && !open && (
        <p className="muted small" style={{ margin: "6px 0 0" }}>This deck has the most questions your plan allows in one deck ({most}).</p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
