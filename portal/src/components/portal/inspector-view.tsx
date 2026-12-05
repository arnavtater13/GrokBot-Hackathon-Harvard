import { useState } from "react";
import { Inbox } from "@/components/inbox";
import { caseFiles, stageLabel } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { BlackHole } from "./black-hole";
import { FileNote } from "./frame";

const toggles = ["Risk", "Safety", "Observations", "Severity"] as const;

export function InspectorView() {
  const live = usePortal((state) => state.live);
  const setNote = usePortal((state) => state.setNote);
  const passToEngineer = usePortal((state) => state.passToEngineer);
  const [openId, setOpenId] = useState("after-the-flood");
  const [on, setOn] = useState<string[]>(["Severity"]);
  const [paper, setPaper] = useState("");
  const [showFlags, setShowFlags] = useState(false);
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];
  const passed = caseFiles.filter((item) => live[item.id]?.stage !== "with_inspector");

  function toggle(name: string) {
    setOn((current) => (current.includes(name) ? current.filter((item) => item !== name) : [...current, name]));
  }

  function send() {
    const lines = [
      on.length ? `Weigh: ${on.join(", ")}.` : "",
      paper ? `Paper in the well: ${paper}.` : "",
      state?.note.trim() ?? "",
    ].filter(Boolean);
    setNote(file.id, lines.join(" "));
    passToEngineer(file.id);
  }

  return (
    <div className="space-y-5">
      <BlackHole title="Voice" heard={paper ? `Paper: ${paper}` : ""} onFile={setPaper} onProject={setOpenId} />

      <div className="grid items-start gap-4 xl:grid-cols-[16rem_minmax(0,1fr)_16rem]">
        <aside className="rounded-2xl border border-line bg-card p-4">
          <h2 className="font-serif text-2xl uppercase">Note to the working engineer</h2>
          <p className="mt-2 text-xs text-muted">
            Project {caseFiles.findIndex((item) => item.id === file.id) + 1} · {file.place}
          </p>
          <textarea
            value={state?.note ?? ""}
            onChange={(event) => setNote(file.id, event.target.value)}
            rows={6}
            className="mt-3 w-full rounded-lg border border-line bg-paper px-3 py-2 text-sm"
            placeholder="What you saw on site that the page does not say."
          />
          {state?.stage === "with_inspector" ? (
            <button type="button" onClick={send} className="mt-3 h-11 w-full rounded-lg bg-brass text-sm font-semibold text-on-brass">
              Send this report
            </button>
          ) : (
            <p className="mt-3 text-sm text-ok">Already with the working engineer.</p>
          )}
        </aside>

        <article className="rounded-2xl border border-line bg-card p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="font-serif text-4xl uppercase leading-none">{file.headline}</h2>
              <p className="mt-2 text-sm text-muted">
                {file.place} · {file.street}
              </p>
              <FileNote file={file.file} />
            </div>
            <button type="button" onClick={() => setShowFlags((value) => !value)} className="h-10 shrink-0 rounded-lg border border-line px-3 text-xs">
              {showFlags ? "Hide flag list" : "All flags"}
            </button>
          </div>
          <div className="mt-4 rounded-xl border border-line bg-paper p-4">
            <p className="text-sm">{file.report.heading}</p>
            <p className="mt-2 text-sm leading-relaxed">{file.report.body}</p>
            <p className="mt-3 text-sm text-urgent">{file.report.marked}</p>
          </div>
          {file.rule ? <p className="mt-3 text-sm leading-relaxed text-muted">{file.rule}</p> : null}
          <h3 className="mt-5 text-xs uppercase tracking-wide text-muted">Toggles</h3>
          <div className="mt-2 flex flex-wrap gap-2">
            {toggles.map((name) => (
              <button
                key={name}
                type="button"
                onClick={() => toggle(name)}
                className={`h-10 rounded-full border px-3 text-sm ${on.includes(name) ? "border-brass bg-navy text-on-navy" : "border-line"}`}
              >
                {name}
              </button>
            ))}
          </div>
        </article>

        <aside>
          <h2 className="font-serif text-2xl uppercase">Passed on</h2>
          <div className="mt-3 grid gap-2">
            {passed.map((item) => {
              const stateForItem = live[item.id];
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setOpenId(item.id)}
                  className="rounded-xl border border-line bg-card px-3 py-3 text-left"
                >
                  <span className="block text-sm font-semibold">
                    {item.place}, {item.street}
                  </span>
                  <span className="mt-1 block text-xs text-brass">{stateForItem ? stageLabel(stateForItem.stage) : ""}</span>
                  {stateForItem?.statusNote ? <span className="mt-1 block text-xs text-muted">{stateForItem.statusNote}</span> : null}
                </button>
              );
            })}
          </div>
        </aside>
      </div>

      {showFlags ? (
        <div className="rounded-2xl border border-line bg-card p-4">
          <Inbox embedded />
        </div>
      ) : null}
    </div>
  );
}
