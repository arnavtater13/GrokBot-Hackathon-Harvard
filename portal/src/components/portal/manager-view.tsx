import { useState } from "react";
import { caseFiles, stageLabel } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { Well } from "./black-hole";
import { caseTrail, FileNote, TrailList } from "./frame";
import { ProjectMap } from "./project-map";
import { HoverNote, ReportPreview, useQuickLook } from "./quick-look";

export function ManagerView() {
  const live = usePortal((state) => state.live);
  const decide = usePortal((state) => state.decide);
  const [openId, setOpenId] = useState("footing-washout");
  const [mode, setMode] = useState<"none" | "deny" | "condition">("none");
  const [text, setText] = useState("");
  const [heard, setHeard] = useState("");
  const [paper, setPaper] = useState("");
  const look = useQuickLook();
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];
  const onDesk = state?.stage === "with_manager";

  return (
    <div className="space-y-5">
      <Well
        heard={[heard && `Heard: ${heard}`, paper && `Paper: ${paper}`].filter(Boolean).join(" · ")}
        onHeard={setHeard}
        onFile={setPaper}
        onProject={setOpenId}
      />

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_15rem]">
        <ProjectMap selectedId={file.id} onSelect={setOpenId} />

        <article className="min-w-0 rounded-2xl border border-line bg-card p-5">
          <p className="text-xs uppercase tracking-[0.18em] text-brass">Project {caseFiles.findIndex((item) => item.id === file.id) + 1}</p>
          <h2 className="mt-1 font-serif text-4xl uppercase leading-none">{file.place}</h2>
          <p className="mt-1 text-sm text-muted">{file.street}</p>
          <FileNote file={file.file} />
          <p className="mt-3 text-sm leading-relaxed">{file.headline}</p>

          <h3 className="mt-5 text-xs uppercase tracking-wide text-muted">Status</h3>
          <p className="mt-1 text-sm">{state ? stageLabel(state.stage) : ""}</p>
          {state?.statusNote ? <p className="mt-1 text-sm text-brass">{state.statusNote}</p> : null}

          <h3 className="mt-4 text-xs uppercase tracking-wide text-muted">Requirements</h3>
          <p className="mt-1 text-sm leading-relaxed">{file.ask}</p>
          <p className="mt-2 text-sm text-muted">{file.crew}</p>
          <p className="mt-1 text-sm text-muted">{file.when}</p>
          <p className="mt-2 text-sm leading-relaxed">
            {file.money[0]?.what}. {file.money[0]?.price}. {file.money[0]?.missing}
          </p>

          <h3 className="mt-4 text-xs uppercase tracking-wide text-muted">Request from the working engineer</h3>
          <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed">{state?.plan || "No plan on this project yet."}</p>
          <TrailList items={caseTrail(state)} />

          {onDesk ? (
            <div className="mt-5 flex flex-wrap gap-2">
              <button type="button" onClick={() => decide(file.id, "approve", "")} className="h-11 rounded-lg bg-[#1f6b45] px-4 text-sm font-semibold text-white">
                Approve
              </button>
              <button type="button" onClick={() => setMode(mode === "deny" ? "none" : "deny")} className="h-11 rounded-lg border border-line px-4 text-sm">
                Deny
              </button>
              <button type="button" onClick={() => setMode(mode === "condition" ? "none" : "condition")} className="h-11 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass">
                Conditional approve
              </button>
            </div>
          ) : (
            <p className="mt-5 text-sm text-muted">{state ? stageLabel(state.stage) : ""}</p>
          )}

          {onDesk && mode !== "none" ? (
            <form
              className="mt-3"
              onSubmit={(event) => {
                event.preventDefault();
                decide(file.id, mode === "deny" ? "deny" : "condition", text);
                setText("");
                setMode("none");
              }}
            >
              <label className="text-sm" htmlFor="decision">
                {mode === "deny" ? "Reason" : "Condition"}
              </label>
              <input
                id="decision"
                value={text}
                onChange={(event) => setText(event.target.value)}
                className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-3 text-sm"
              />
              <button type="submit" className="mt-3 h-10 rounded-lg bg-navy px-4 text-sm text-on-navy">
                {mode === "deny" ? "Send the denial" : "Send the condition"}
              </button>
            </form>
          ) : null}
        </article>

        <aside className="grid gap-2">
          <h2 className="font-serif text-2xl uppercase">Projects</h2>
          {caseFiles.map((item, index) => (
            <div
              key={item.id}
              className="relative"
              onMouseEnter={() => look.setHoverId(item.id)}
              onMouseLeave={() => look.setHoverId((current) => (current === item.id ? null : current))}
            >
              <button
                type="button"
                draggable
                onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)}
                onClick={() => {
                  setOpenId(item.id);
                  setMode("none");
                }}
                className={`w-full rounded-xl border px-3 py-3 text-left ${item.id === file.id ? "border-brass bg-navy" : "border-line bg-card"}`}
              >
                <span className="block font-serif text-xl uppercase">Project {index + 1}</span>
                <span className="mt-1 block text-xs text-muted">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs text-brass">{live[item.id] ? stageLabel(live[item.id].stage) : ""}</span>
              </button>
              {look.hoverId === item.id ? <HoverNote id={item.id} /> : null}
            </div>
          ))}
        </aside>
      </div>
      <ReportPreview id={look.openId} onClose={() => look.setOpenId(null)} />
    </div>
  );
}
