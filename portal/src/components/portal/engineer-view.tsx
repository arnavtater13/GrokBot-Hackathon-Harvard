import { useMemo, useState } from "react";
import { caseFiles, findCase, plainPlan, progressFor, stageLabel } from "@/data/cases";
import { draftPlan, readPlan } from "@/lib/plan.functions";
import { usePortal } from "@/lib/portal-store";
import { BlackHole } from "./black-hole";
import { BubbleLine, caseTrail, TrailList } from "./frame";
import { ProjectMap } from "./project-map";

export function EngineerView() {
  const live = usePortal((state) => state.live);
  const savePlan = usePortal((state) => state.savePlan);
  const passToManager = usePortal((state) => state.passToManager);
  const setStatusNote = usePortal((state) => state.setStatusNote);
  const incoming = caseFiles.filter((item) => {
    const stage = live[item.id]?.stage;
    return stage === "with_engineer" || stage === "needs_changes";
  });
  const [well, setWell] = useState<string[]>(incoming.map((item) => item.id));
  const [speech, setSpeech] = useState("");
  const [planText, setPlanText] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [focus, setFocus] = useState(incoming[0]?.id ?? caseFiles[0].id);
  const [statusDraft, setStatusDraft] = useState(live[focus]?.statusNote ?? "");

  const facts = useMemo(() => {
    return well
      .map((id) => {
        const file = findCase(id);
        const state = live[id];
        return [file.headline, file.ask, file.why, file.crew, state?.note ? `Inspection note: ${state.note}` : ""]
          .filter(Boolean)
          .join("\n");
      })
      .join("\n\n");
  }, [well, live]);

  function addToWell(id: string) {
    setWell((current) => (current.includes(id) ? current : [...current, id]));
    setFocus(id);
    setSent(false);
  }

  async function buildPlan(said = speech) {
    if (!well.length) return;
    setBusy(true);
    setSent(false);
    try {
      const result = await draftPlan({ data: { speech: said, facts } });
      const written = result.ok
        ? (() => {
            const parsed = readPlan(result.text);
            return [parsed.heard, ...parsed.steps, parsed.conflict, parsed.ask].filter(Boolean).join("\n\n");
          })()
        : plainPlan(well, said);
      setPlanText(written);
      for (const id of well) savePlan(id, written);
    } catch {
      const written = plainPlan(well, said);
      setPlanText(written);
      for (const id of well) savePlan(id, written);
    } finally {
      setBusy(false);
    }
  }

  const focused = findCase(focus);

  return (
    <div className="space-y-5">
      <BlackHole
        title="Voice"
        heard={speech ? `Heard: ${speech}` : well.length ? `${well.length} in the well` : ""}
        onHeard={(text) => {
          setSpeech(text);
          void buildPlan(text);
        }}
        onProject={addToWell}
        onFile={(name) => setSpeech((current) => `${current} Paper received: ${name}`.trim())}
      />

      <section>
        <h2 className="font-serif text-2xl uppercase">Ongoing projects</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {caseFiles.map((item, index) => {
            const state = live[item.id];
            const bar = progressFor(item.id, state?.stage ?? "with_inspector");
            return (
              <button
                key={item.id}
                type="button"
                draggable
                onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                onClick={() => {
                  setFocus(item.id);
                  setStatusDraft(state?.statusNote ?? "");
                }}
                className={`rounded-xl border p-3 text-left ${item.id === focus ? "border-brass" : "border-line"} bg-card`}
              >
                <span className="font-serif text-xl uppercase">Project {index + 1}</span>
                <span className="mt-1 block text-sm">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs text-muted">{state ? stageLabel(state.stage) : ""}</span>
                <BubbleLine pct={bar.pct} tone={bar.tone} />
              </button>
            );
          })}
        </div>
      </section>

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)_15rem]">
        <div>
          <ProjectMap selectedId={focus} onSelect={setFocus} compact />
          <p className="mt-3 text-sm leading-relaxed text-muted">{focused.why}</p>
        </div>

        <article className="rounded-2xl border border-line bg-card p-5">
          <h2 className="font-serif text-3xl uppercase">Action plan</h2>
          <textarea
            value={speech}
            onChange={(event) => setSpeech(event.target.value)}
            rows={2}
            placeholder="Say the week, the crews, and what must not be combined."
            className="mt-3 w-full rounded-lg border border-line bg-paper px-3 py-2 text-sm"
          />
          <button
            type="button"
            disabled={busy || !well.length}
            onClick={() => void buildPlan()}
            className="mt-3 h-11 rounded-lg bg-navy px-4 text-sm text-on-navy disabled:opacity-50"
          >
            {busy ? "Building…" : "Build the plan from the well"}
          </button>
          <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed">{planText || "Drop projects into the voice well, then build the plan."}</p>
          {planText ? (
            <button
              type="button"
              onClick={() => {
                passToManager(well);
                setSent(true);
              }}
              className="mt-4 h-11 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass"
            >
              Send this plan up
            </button>
          ) : null}
          {sent ? <p className="mt-3 text-sm font-medium text-ok">Sent ✓</p> : null}

          <label className="mt-6 block text-sm" htmlFor="status-back">
            Status back to inspection · {focused.place}
          </label>
          <textarea
            id="status-back"
            value={statusDraft}
            onChange={(event) => setStatusDraft(event.target.value)}
            rows={2}
            className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-2 text-sm"
            placeholder="In progress, delayed, or waiting on a measure."
          />
          <button
            type="button"
            onClick={() => setStatusNote(focus, statusDraft)}
            className="mt-2 h-10 rounded-lg border border-line px-3 text-sm"
          >
            Send status to inspection
          </button>
          <TrailList items={caseTrail(live[focus])} />
        </article>

        <aside>
          <h2 className="font-serif text-2xl uppercase">New from inspection</h2>
          <div className="mt-3 grid gap-2">
            {incoming.length === 0 ? <p className="text-sm text-muted">Nothing new from inspection.</p> : null}
            {incoming.map((item) => (
              <button
                key={item.id}
                type="button"
                draggable
                onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                onClick={() => addToWell(item.id)}
                className="rounded-xl border border-line bg-card px-3 py-3 text-left"
              >
                <span className="block text-sm font-semibold">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs text-muted">{item.headline}</span>
                {well.includes(item.id) ? <span className="mt-1 block text-xs text-brass">In the well</span> : null}
              </button>
            ))}
          </div>
        </aside>
      </div>
    </div>
  );
}
