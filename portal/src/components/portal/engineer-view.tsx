import { useEffect, useMemo, useState } from "react";
import { caseFiles, findCase, plainPlan, progressFor, stageLabel } from "@/data/cases";
import { draftPlan, readPlan } from "@/lib/plan.functions";
import { usePortal } from "@/lib/portal-store";
import { Well } from "./black-hole";
import { BubbleLine, caseTrail, TrailList } from "./frame";
import { ProjectMap } from "./project-map";
import { HoverNote, ReportPreview, useQuickLook } from "./quick-look";

const STATUSES = ["In progress", "Delayed", "Waiting on a measure"] as const;

function barTone(pct: number): "red" | "yellow" | "green" {
  if (pct >= 70) return "green";
  if (pct >= 40) return "yellow";
  return "red";
}

export function EngineerView() {
  const live = usePortal((state) => state.live);
  const savePlan = usePortal((state) => state.savePlan);
  const passToManager = usePortal((state) => state.passToManager);
  const setStatusNote = usePortal((state) => state.setStatusNote);
  const incoming = caseFiles.filter((item) => {
    const stage = live[item.id]?.stage;
    return stage === "with_engineer" || stage === "needs_changes";
  });
  const [well, setWell] = useState<string[]>(["after-the-flood"]);
  const [speech, setSpeech] = useState("");
  const [planText, setPlanText] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [focus, setFocus] = useState("after-the-flood");
  const [extra, setExtra] = useState<Record<string, string>>({});
  const look = useQuickLook();
  const focused = findCase(focus);
  const focusedLive = live[focus];

  useEffect(() => {
    const ashfield = incoming.find((item) => item.id === "after-the-flood");
    if (!ashfield) return;
    setWell((current) => (current.includes("after-the-flood") ? current : ["after-the-flood", ...current]));
  }, [incoming]);

  const facts = useMemo(() => {
    const ids = well.length ? well : [focus];
    return ids
      .map((id) => {
        const file = findCase(id);
        const state = live[id];
        return [file.headline, file.ask, file.why, file.crew, file.when, state?.note ? `Inspection note: ${state.note}` : ""].filter(Boolean).join("\n");
      })
      .join("\n\n");
  }, [well, focus, live]);

  function addToWell(id: string) {
    setWell((current) => (current.includes(id) ? current : [...current, id]));
    setFocus(id);
    setSent(false);
  }

  function toggleWell(id: string) {
    setWell((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
    setFocus(id);
    setSent(false);
  }

  async function buildPlan() {
    const ids = well.length ? well : [focus];
    setBusy(true);
    setSent(false);
    let written = plainPlan(ids, speech);
    try {
      const result = await draftPlan({ data: { speech, facts } });
      if (result.ok) {
        const parsed = readPlan(result.text);
        const fromModel = [parsed.heard, ...parsed.steps, parsed.conflict, parsed.ask].filter(Boolean).join("\n\n");
        if (fromModel.trim() && /Monday|Tuesday|Wednesday/.test(fromModel)) written = fromModel;
      }
    } catch {
      written = plainPlan(ids, speech);
    }
    setPlanText(written);
    for (const id of ids) savePlan(id, written);
    setBusy(false);
  }

  function mark(status: (typeof STATUSES)[number]) {
    const note = extra[focus]?.trim();
    setStatusNote(focus, note ? `${status}. ${note}` : status);
  }

  function sendUp() {
    const ids = (well.length ? well : [focus]).filter((id) => caseFiles.some((item) => item.id === id));
    passToManager(ids);
    for (const id of ids) {
      const note = extra[id]?.trim();
      setStatusNote(id, note ? `Waiting on a measure. ${note}` : "Waiting on a measure");
    }
    setSent(true);
  }

  const shownStatus = focusedLive?.statusNote ?? "";

  return (
    <div className="flex flex-col gap-4">
      <Well
        heard={speech ? `Heard: ${speech}` : well.length ? `${well.length} in the well` : ""}
        onHeard={(text) => {
          setSpeech(text);
          const hit = caseFiles.find((item) => text.toLowerCase().includes(item.place.toLowerCase()) || text.toLowerCase().includes(item.street.toLowerCase()));
          if (hit) addToWell(hit.id);
        }}
        onProject={addToWell}
        onFile={(name) => setSpeech((current) => `${current} Paper: ${name}`.trim())}
      />

      <div className="grid items-start gap-4 xl:grid-cols-[18rem_minmax(0,1fr)_17rem]">
        <div className="grid gap-3">
          <section className="max-h-80 overflow-y-auto rounded-2xl border border-line bg-card p-3">
            <h2 className="font-serif text-2xl uppercase">Ongoing</h2>
            <div className="mt-2 grid gap-2">
              {caseFiles.map((item, index) => {
                const state = live[item.id];
                const bar = progressFor(item.id, state?.stage ?? "with_inspector");
                const tone = barTone(bar.pct);
                return (
                  <div key={item.id} className="relative" onMouseEnter={() => look.setHoverId(item.id)} onMouseLeave={() => look.setHoverId((current) => (current === item.id ? null : current))}>
                    <button
                      type="button"
                      draggable
                      onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                      onClick={() => setFocus(item.id)}
                      className={`w-full rounded-xl border px-3 py-2 text-left ${item.id === focus ? "border-brass" : "border-line"} bg-[#071422]`}
                    >
                      <span className="block text-sm font-semibold">
                        Project {index + 1} · {item.place}
                      </span>
                      <span className="block text-xs text-muted">{item.street}</span>
                      <span className="mt-1 block text-xs text-muted">{state ? stageLabel(state.stage) : ""}</span>
                      <span className="mt-1 block text-xs">{bar.pct}% complete</span>
                      <BubbleLine pct={bar.pct} tone={tone} />
                    </button>
                    {look.hoverId === item.id ? <HoverNote id={item.id} /> : null}
                  </div>
                );
              })}
            </div>
          </section>
          <ProjectMap selectedId={focus} onSelect={setFocus} compact />
        </div>

        <article className="rounded-2xl border border-line bg-card p-5">
          <h2 className="font-serif text-3xl uppercase">Action plan</h2>
          <p className="mt-1 text-sm text-muted">
            {focused.place}, {focused.street}
          </p>
          <p className="mt-3 text-sm leading-relaxed">{focused.headline}</p>
          <p className="mt-2 text-sm leading-relaxed text-muted">{focused.why}</p>
          <div className="mt-3 rounded-xl border border-line bg-[#071422] p-3">
            <p className="text-xs text-brass">{focused.report.heading}</p>
            <p className="mt-1 text-sm leading-relaxed">{focused.report.body}</p>
            <p className="mt-2 text-sm text-urgent">{focused.report.marked}</p>
          </div>
          <button type="button" disabled={busy} onClick={() => void buildPlan()} className="mt-4 h-11 rounded-lg bg-navy px-4 text-sm text-on-navy disabled:opacity-50">
            {busy ? "Building…" : "Build the plan"}
          </button>
          <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed">{planText || "Press build. The well already has the files. Speak only if you want to add something."}</p>
          {planText ? (
            <button type="button" onClick={sendUp} className="mt-4 h-11 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass">
              Send this plan up
            </button>
          ) : null}
          {sent ? <p className="mt-3 text-sm font-medium text-ok">Sent. Inspection can see: waiting on a measure.</p> : null}

          <h3 className="mt-6 text-xs uppercase tracking-wide text-muted">Status back to inspection</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {STATUSES.map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => mark(status)}
                className={`h-10 rounded-full border px-3 text-sm ${shownStatus.startsWith(status) ? "border-brass bg-navy text-on-navy" : "border-line"}`}
              >
                {status}
              </button>
            ))}
          </div>
          <label className="mt-3 block text-sm" htmlFor="extra-note">
            Additional notes
          </label>
          <textarea
            id="extra-note"
            value={extra[focus] ?? ""}
            onChange={(event) => {
              const value = event.target.value;
              setExtra((current) => ({ ...current, [focus]: value }));
              const status = STATUSES.find((item) => shownStatus.startsWith(item));
              if (status) setStatusNote(focus, value.trim() ? `${status}. ${value.trim()}` : status);
            }}
            rows={2}
            className="mt-1 w-full rounded-lg border border-line bg-[#071422] px-3 py-2 text-sm"
            placeholder="Anything inspection should know about this job."
          />
          <TrailList items={caseTrail(focusedLive)} />
        </article>

        <aside className="rounded-2xl border border-line bg-card p-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-serif text-2xl uppercase">New from inspection</h2>
          </div>
          <button
            type="button"
            onClick={() => setWell(incoming.map((item) => item.id))}
            className="mt-2 h-9 rounded-full border border-line px-3 text-xs"
          >
            Select all
          </button>
          <div className="mt-2 grid gap-2">
            {incoming.length === 0 ? <p className="text-sm text-muted">Nothing new from inspection.</p> : null}
            {incoming.map((item) => (
              <div key={item.id} className="relative" onMouseEnter={() => look.setHoverId(item.id)} onMouseLeave={() => look.setHoverId((current) => (current === item.id ? null : current))}>
                <button
                  type="button"
                  draggable
                  onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                  onClick={() => toggleWell(item.id)}
                  className={`w-full rounded-xl border px-3 py-3 text-left ${well.includes(item.id) ? "border-brass" : "border-line"} bg-[#071422]`}
                >
                  <span className="block text-sm font-semibold">
                    {item.place}, {item.street}
                  </span>
                  <span className="mt-1 block text-xs text-muted">{item.headline}</span>
                  {well.includes(item.id) ? <span className="mt-1 block text-xs text-brass">Selected</span> : <span className="mt-1 block text-xs text-muted">Click to select, or drag into the well</span>}
                </button>
                {look.hoverId === item.id ? <HoverNote id={item.id} /> : null}
              </div>
            ))}
          </div>
        </aside>
      </div>
      <ReportPreview id={look.openId} onClose={() => look.setOpenId(null)} />
    </div>
  );
}
