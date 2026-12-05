import { useMemo, useState } from "react";
import { progressFor, stageLabel } from "@/data/cases";
import { jobById, jobs, jobsByScore, type BridgeJob } from "@/data/bridges";
import { draftPlan, readPlan } from "@/lib/plan.functions";
import { usePortal } from "@/lib/portal-store";
import { heardLine, matchSpeech, Well } from "./black-hole";
import { BubbleLine, caseTrail, TrailList } from "./frame";
import { ProjectMap } from "./project-map";

const STATUSES = ["In progress", "Delayed", "Waiting on a measure"] as const;

export function EngineerView() {
  const live = usePortal((state) => state.live);
  const savePlan = usePortal((state) => state.savePlan);
  const passToManager = usePortal((state) => state.passToManager);
  const setStatusNote = usePortal((state) => state.setStatusNote);
  const incoming = jobsByScore.filter((item) => item.flags > 0).slice(0, 16);
  const ongoing = jobs.filter((item) => item.story || item.rating <= 3);
  const [well, setWell] = useState<string[]>(["two-inspections-disagree", "winter-shoring"]);
  const [speech, setSpeech] = useState("");
  const [plans, setPlans] = useState<Record<string, string>>({});
  const [marks, setMarks] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [focus, setFocus] = useState(incoming[0]?.id ?? jobs[0].id);
  const focused = jobById(focus);

  const facts = useMemo(() => {
    const ids = well.length ? well : [focus];
    return ids
      .map((id) => {
        const job = jobById(id);
        return `${job.place}, ${job.street} (${job.bdept}). ${job.headline} Crew: ${job.crew}. District: ${job.district}. Rating ${job.rating}. ${job.ask}`;
      })
      .join("\n\n");
  }, [well, focus]);

  function addToWell(id: string) {
    setWell((current) => (current.includes(id) ? current : [...current, id]));
    setFocus(id);
    setSent(false);
  }

  function localPlan(said: string) {
    const ids = well.length ? well : [focus];
    const chosen = ids.map(jobById);
    const districts = new Set(chosen.map((item) => item.district));
    const steps = chosen.map((item) => `${item.place}, ${item.street}. ${item.headline} Use the ${item.crew}.`);
    const split = districts.size > 1 ? "Berkshires work and Boston work cannot share a crew this week." : "These sit in one district, so one mobilization can cover them.";
    const heard = said.trim() ? `Heard from the well: ${said.trim()}` : "Built from the files on the desk. Nothing extra was spoken.";
    return [heard, ...steps, split, "Unit prices are on file. There is no dollar total until someone measures the quantity."].join("\n\n");
  }

  async function buildPlan() {
    const ids = well.length ? well : [focus];
    setBusy(true);
    setSent(false);
    let written = localPlan(speech);
    try {
      const result = await draftPlan({ data: { speech, facts } });
      if (result.ok) {
        const parsed = readPlan(result.text);
        const fromModel = [parsed.heard, ...parsed.steps, parsed.conflict, parsed.ask].filter(Boolean).join("\n\n");
        if (fromModel.trim()) written = fromModel;
      }
    } catch {
      written = localPlan(speech);
    }
    setPlans((current) => ({ ...current, [focus]: written }));
    for (const id of ids) {
      if (jobById(id).story) savePlan(id, written);
    }
    setBusy(false);
  }

  function mark(status: (typeof STATUSES)[number]) {
    setMarks((current) => ({ ...current, [focus]: status }));
    if (focused.story) setStatusNote(focus, status);
  }

  const shownPlan = plans[focus] || (focused.story ? live[focus]?.plan : "") || "";
  const shownStatus = marks[focus] || (focused.story ? live[focus]?.statusNote : "") || "";

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <Well
        heard={speech ? heardLine(speech) : well.length ? `${well.length} in the well` : ""}
        onHeard={(text) => {
          setSpeech(text);
          const hit = matchSpeech(text);
          if (hit) addToWell(hit.id);
        }}
        onProject={addToWell}
        onFile={(name) => setSpeech((current) => `${current} Paper: ${name}`.trim())}
      />
      <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[16rem_minmax(0,1fr)_16rem]">
        <div className="flex min-h-0 flex-col gap-3">
          <section className="min-h-0 flex-1 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/80 p-3">
            <h2 className="font-serif text-xl uppercase">Ongoing</h2>
            <div className="mt-2 grid gap-2">
              {ongoing.map((item) => (
                <JobButton key={item.bdept} item={item} active={item.id === focus} onPick={setFocus} />
              ))}
            </div>
          </section>
          <ProjectMap selectedId={focus} onSelect={setFocus} compact />
        </div>
        <article className="min-h-0 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/90 p-4">
          <h2 className="font-serif text-3xl uppercase">Action plan</h2>
          <p className="mt-1 text-sm text-muted">
            {focused.place}, {focused.street} · {focused.bdept}
          </p>
          <p className="mt-2 text-sm leading-relaxed">{focused.headline}</p>
          <button
            type="button"
            disabled={busy}
            onClick={() => void buildPlan()}
            className="mt-4 h-11 rounded-full bg-navy px-5 text-sm text-on-navy disabled:opacity-50"
          >
            {busy ? "Building…" : "Build the plan"}
          </button>
          <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed">{shownPlan || "The well already has the files. Press build. Speak only if you want to add something."}</p>
          {shownPlan ? (
            <button
              type="button"
              onClick={() => {
                passToManager(well.filter((id) => jobById(id).story));
                setSent(true);
              }}
              className="mt-4 h-11 rounded-full bg-brass px-4 text-sm font-semibold text-on-brass"
            >
              Send this plan up
            </button>
          ) : null}
          {sent ? <p className="mt-3 text-sm font-medium text-ok">Sent ✓</p> : null}
          <h3 className="mt-6 text-xs uppercase tracking-wide text-muted">Status back to inspection</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {STATUSES.map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => mark(status)}
                className={`h-10 rounded-full border px-3 text-sm ${shownStatus === status ? "border-brass bg-navy text-on-navy" : "border-[#1d4e73]"}`}
              >
                {status}
              </button>
            ))}
          </div>
          <TrailList items={caseTrail(focused.story ? live[focus] : undefined)} />
        </article>
        <aside className="min-h-0 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/80 p-3">
          <h2 className="font-serif text-xl uppercase">New from inspection</h2>
          <div className="mt-2 grid gap-2">
            {incoming.map((item) => (
              <button
                key={item.bdept}
                type="button"
                draggable
                onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                onClick={() => addToWell(item.id)}
                className="rounded-xl border border-[#1d4e73] bg-[#071422] px-3 py-2 text-left"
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

function JobButton({ item, active, onPick }: { item: BridgeJob; active: boolean; onPick: (id: string) => void }) {
  const bar = item.story ? progressFor(item.id, "with_engineer") : { pct: Math.max(15, 100 - item.rating * 10), tone: item.rating <= 3 ? ("red" as const) : ("yellow" as const) };
  return (
    <button
      type="button"
      draggable
      onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
      onClick={() => onPick(item.id)}
      className={`rounded-xl border px-3 py-2 text-left ${active ? "border-brass" : "border-[#1d4e73]"} bg-[#071422]`}
    >
      <span className="block text-sm font-semibold">
        {item.place}, {item.street}
      </span>
      <span className="block text-xs text-muted">{item.story ? stageLabel("with_engineer") : `Rating ${item.rating}`}</span>
      <BubbleLine pct={bar.pct} tone={bar.tone} />
    </button>
  );
}
