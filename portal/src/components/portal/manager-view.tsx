import { useState } from "react";
import { stageLabel } from "@/data/cases";
import { jobById, jobsByScore, storyNumber } from "@/data/bridges";
import { usePortal } from "@/lib/portal-store";
import { heardLine, matchSpeech, Well } from "./black-hole";
import { caseTrail, FileNote, meterColor, TrailList } from "./frame";
import { ProjectMap } from "./project-map";

export function ManagerView() {
  const live = usePortal((state) => state.live);
  const decide = usePortal((state) => state.decide);
  const [openId, setOpenId] = useState("footing-washout");
  const [mode, setMode] = useState<"none" | "deny" | "condition">("none");
  const [text, setText] = useState("");
  const [heard, setHeard] = useState("");
  const [paper, setPaper] = useState("");
  const [calls, setCalls] = useState<Record<string, string>>({});
  const job = jobById(openId);
  const state = job.story ? live[job.id] : undefined;
  const onDesk = job.story && state?.stage === "with_manager";
  const number = storyNumber(job.id);

  function hear(said: string) {
    const hit = matchSpeech(said);
    if (hit) setOpenId(hit.id);
    setHeard(heardLine(said));
    if (/\bapprove\b/i.test(said) && hit?.story && live[hit.id]?.stage === "with_manager") decide(hit.id, "approve", "");
  }

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <Well heard={[heard, paper && `Paper: ${paper}`].filter(Boolean).join(" ")} onHeard={hear} onFile={setPaper} onProject={setOpenId} />
      <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[minmax(0,1.35fr)_minmax(18rem,1fr)_15rem]">
        <ProjectMap selectedId={job.id} onSelect={setOpenId} />
        <article className="min-h-0 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/90 p-4">
          <p className="text-xs uppercase tracking-[0.18em] text-brass">{number ? `Project ${number}` : job.district}</p>
          <h2 className="mt-1 font-serif text-4xl uppercase leading-none">{job.place}</h2>
          <p className="mt-1 text-sm text-muted">{job.street}</p>
          <FileNote file={job.bdept} />
          <p className="mt-3 text-sm leading-relaxed">{job.headline}</p>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center">
            <Meter label="Rating" value={job.rating} />
            <Meter label="Flags" value={job.flags} />
            <Meter label="Risk" value={job.risk} />
          </div>
          <h3 className="mt-4 text-xs uppercase tracking-wide text-muted">Status</h3>
          <p className="mt-1 text-sm">{state ? stageLabel(state.stage) : calls[job.id] || "On the state file"}</p>
          <h3 className="mt-3 text-xs uppercase tracking-wide text-muted">What it needs</h3>
          <p className="mt-1 text-sm leading-relaxed">{job.ask}</p>
          <p className="mt-2 text-sm text-muted">{job.crew}</p>
          <h3 className="mt-3 text-xs uppercase tracking-wide text-muted">From the working engineer</h3>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed">{state?.plan || "No plan on this bridge yet."}</p>
          <TrailList items={caseTrail(state)} />
          {onDesk || !job.story ? (
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => {
                  if (job.story) decide(job.id, "approve", "");
                  else setCalls((current) => ({ ...current, [job.id]: "Approved" }));
                }}
                className="h-10 rounded-full bg-[#1f6b45] px-4 text-sm font-semibold text-white"
              >
                Approve
              </button>
              <button type="button" onClick={() => setMode(mode === "deny" ? "none" : "deny")} className="h-10 rounded-full border border-[#1d4e73] px-4 text-sm">
                Deny
              </button>
              <button
                type="button"
                onClick={() => setMode(mode === "condition" ? "none" : "condition")}
                className="h-10 rounded-full bg-brass px-4 text-sm font-semibold text-on-brass"
              >
                Conditional approve
              </button>
            </div>
          ) : (
            <p className="mt-4 text-sm text-muted">{state ? stageLabel(state.stage) : ""}</p>
          )}
          {mode !== "none" ? (
            <form
              className="mt-3"
              onSubmit={(event) => {
                event.preventDefault();
                if (job.story) decide(job.id, mode === "deny" ? "deny" : "condition", text);
                else setCalls((current) => ({ ...current, [job.id]: mode === "deny" ? `Denied. ${text}` : `Conditional. ${text}` }));
                setText("");
                setMode("none");
              }}
            >
              <input
                value={text}
                onChange={(event) => setText(event.target.value)}
                placeholder={mode === "deny" ? "Reason" : "Condition"}
                className="w-full rounded-lg border border-[#1d4e73] bg-[#071422] px-3 py-2 text-sm"
              />
              <button type="submit" className="mt-2 h-10 rounded-full bg-navy px-4 text-sm text-on-navy">
                Send
              </button>
            </form>
          ) : null}
        </article>
        <aside className="min-h-0 overflow-y-auto">
          <h2 className="font-serif text-2xl uppercase">Projects</h2>
          <div className="mt-2 grid gap-2">
            {jobsByScore.slice(0, 12).map((item) => {
              const n = storyNumber(item.id);
              return (
                <button
                  key={item.bdept}
                  type="button"
                  draggable
                  onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                  onClick={() => {
                    setOpenId(item.id);
                    setMode("none");
                  }}
                  className={`rounded-xl border px-3 py-2 text-left ${item.id === job.id ? "border-brass bg-navy" : "border-[#1d4e73] bg-card"}`}
                >
                  <span className="block font-serif text-lg uppercase">{n ? `Project ${n}` : item.place}</span>
                  <span className="block text-xs text-muted">
                    {item.place}, {item.street}
                  </span>
                  <span className={`block text-xs ${meterColor(item.risk)}`}>Rating {item.rating} · {item.flags} flags</span>
                </button>
              );
            })}
          </div>
        </aside>
      </div>
    </div>
  );
}

function Meter({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl border border-[#1d4e73] bg-[#071422] px-2 py-2">
      <p className="text-[10px] uppercase tracking-wide text-muted">{label}</p>
      <p className={`font-serif text-3xl leading-none ${meterColor(label === "Rating" ? 10 - value : value)}`}>{value}</p>
    </div>
  );
}
