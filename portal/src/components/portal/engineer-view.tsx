import { useMemo, useState } from "react";
import { caseFiles, findCase, plainPlan } from "@/data/cases";
import { draftPlan, readPlan } from "@/lib/plan.functions";
import { usePortal } from "@/lib/portal-store";
import { FileNote, TrailList, caseTrail } from "./frame";

interface Heard {
  heard: string;
  steps: string[];
  conflict: string;
  ask: string;
}

export function EngineerView() {
  const live = usePortal((state) => state.live);
  const savePlan = usePortal((state) => state.savePlan);
  const passToManager = usePortal((state) => state.passToManager);
  const mine = caseFiles.filter((item) => {
    const stage = live[item.id]?.stage;
    return stage === "with_engineer" || stage === "needs_changes";
  });
  const [picked, setPicked] = useState<string[]>(mine.map((item) => item.id));
  const [speech, setSpeech] = useState(
    "Thursday is Bellevue Street. Do not hire a repair crew until the two inspections agree. Friday is Canterbury Street. Take the shoring off winter hold, and do not leave it with the maintenance crew.",
  );
  const [listening, setListening] = useState(false);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState<Heard | null>(null);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");

  const facts = useMemo(() => {
    return picked
      .map((id) => {
        const file = findCase(id);
        const state = live[id];
        return [
          `${file.place}, ${file.street}. ${file.headline}`,
          `Ask: ${file.ask}`,
          `Why: ${file.why}`,
          `Crew: ${file.crew}`,
          `Timing: ${file.when}`,
          file.money.map((line) => `${line.what}: ${line.price}. ${line.missing}`).join(" "),
          state?.limit ? `Manager limit: ${state.limit}` : "",
        ]
          .filter(Boolean)
          .join("\n");
      })
      .join("\n\n");
  }, [picked, live]);

  function toggle(id: string) {
    setPicked((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  }

  function listen() {
    const speechWindow = window as Window & {
      SpeechRecognition?: new () => SpeechRec;
      webkitSpeechRecognition?: new () => SpeechRec;
    };
    const Ctor = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!Ctor) {
      setError("This browser will not open the microphone. Type the same sentence.");
      return;
    }
    const rec = new Ctor();
    rec.lang = "en-US";
    rec.onresult = (event) => {
      const said = event.results[0]?.[0]?.transcript;
      if (said) setSpeech(said);
      setListening(false);
    };
    rec.onerror = () => {
      setListening(false);
      setError("The microphone did not come through. Type the sentence instead.");
    };
    rec.onend = () => setListening(false);
    setError("");
    setListening(true);
    rec.start();
  }

  async function askPlanner() {
    if (!picked.length) return;
    setBusy(true);
    setError("");
    setSent(false);
    try {
      const result = await draftPlan({ data: { speech, facts } });
      if (!result.ok) {
        const fallback = plainPlan(picked, speech);
        setDraft({ heard: "", steps: [fallback], conflict: "", ask: "" });
        for (const id of picked) savePlan(id, fallback);
        setError("Showing a draft from the records on file.");
        return;
      }
      const parsed = readPlan(result.text);
      const written = [parsed.heard, ...parsed.steps, parsed.conflict, parsed.ask].filter(Boolean).join("\n\n");
      setDraft(parsed);
      for (const id of picked) savePlan(id, written);
    } catch {
      const fallback = plainPlan(picked, speech);
      setDraft({ heard: "", steps: [fallback], conflict: "", ask: "" });
      for (const id of picked) savePlan(id, fallback);
      setError("Showing a draft from the records on file.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[17rem_1fr]">
      <aside className="min-w-0">
        <h2 className="font-serif text-2xl text-navy">Jobs on your desk</h2>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {mine.length
            ? `${mine.length} waiting. Pick the ones to plan together.`
            : "Nothing new. Sign in as Elena and pass a report, or as Ruth if a plan is already waiting."}
        </p>
        <div className="mt-4 grid gap-2">
          {mine.map((item) => {
            const on = picked.includes(item.id);
            const limited = live[item.id]?.stage === "needs_changes";
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => toggle(item.id)}
                className={`rounded-xl border px-3 py-3 text-left ${on ? "border-navy bg-card" : "border-line"}`}
              >
                <span className="block text-sm font-semibold">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs leading-relaxed text-muted">
                  {limited ? "Ruth sent a limit. Revise this." : item.headline}
                </span>
              </button>
            );
          })}
        </div>
      </aside>

      <section className="min-w-0">
        <div className="flex flex-col items-center rounded-card border border-line bg-card px-5 py-8 text-center">
          <button
            type="button"
            onClick={listen}
            className={`grid h-28 w-28 place-items-center rounded-full bg-brass text-sm font-semibold text-on-brass ${
              listening ? "motion-safe:animate-pulse" : ""
            }`}
            aria-pressed={listening}
          >
            {listening ? "Listening" : "Speak"}
          </button>
          <p className="mt-4 max-w-md text-sm leading-relaxed text-muted">
            Tell it your days, the crews you have, and what must not be combined. Or edit the sentence.
          </p>
          <label className="sr-only" htmlFor="speech">
            What you want the plan to respect
          </label>
          <textarea
            id="speech"
            value={speech}
            onChange={(event) => setSpeech(event.target.value)}
            rows={3}
            className="mt-4 w-full rounded-lg border border-line bg-paper px-3 py-2 text-left text-sm"
          />
          <button
            type="button"
            disabled={busy || !picked.length}
            onClick={askPlanner}
            className="mt-4 h-12 rounded-lg bg-navy px-5 text-sm font-semibold text-on-navy disabled:opacity-50"
          >
            {busy ? "Drafting…" : "Draft the plan"}
          </button>
          {error ? <p className="mt-3 text-sm text-muted">{error}</p> : null}
        </div>

        {draft ? (
          <article className="mt-4 rounded-card border border-line bg-card p-5">
            <h3 className="font-serif text-2xl text-navy">Plan to send Ruth</h3>
            {draft.heard ? <p className="mt-3 text-sm leading-relaxed">{draft.heard}</p> : null}
            <ol className="mt-4 space-y-3">
              {draft.steps.map((step) => (
                <li key={step} className="text-sm leading-relaxed">
                  {step}
                </li>
              ))}
            </ol>
            {draft.conflict ? <p className="mt-4 text-sm leading-relaxed text-urgent">{draft.conflict}</p> : null}
            {draft.ask ? <p className="mt-3 text-sm leading-relaxed">{draft.ask}</p> : null}
            <button
              type="button"
              onClick={() => {
                passToManager(picked);
                setSent(true);
              }}
              className="mt-5 h-12 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass"
            >
              Send this plan to Ruth
            </button>
            {sent ? <p className="mt-3 text-sm font-medium text-ok">Sent ✓</p> : null}
          </article>
        ) : null}

        <div className="mt-4 grid gap-3">
          {picked.map((id) => {
            const file = findCase(id);
            const state = live[id];
            return (
              <article key={id} className="rounded-xl border border-line bg-paper p-4">
                <p className="text-sm font-semibold">
                  {file.place}, {file.street}
                </p>
                <p className="mt-1 text-sm leading-relaxed text-muted">{file.why}</p>
                {state?.limit ? (
                  <p className="mt-2 text-sm text-urgent">Ruth’s limit: {state.limit}</p>
                ) : null}
                <TrailList items={caseTrail(state)} />
                <p className="mt-2 text-sm">
                  {file.money[0]?.what}: {file.money[0]?.price}. {file.money[0]?.missing}
                </p>
                <FileNote file={file.file} />
              </article>
            );
          })}
        </div>
      </section>
    </div>
  );
}

interface SpeechRec {
  lang: string;
  start: () => void;
  onresult: (event: { results: { 0?: { 0?: { transcript?: string } } } }) => void;
  onerror: () => void;
  onend: () => void;
}
