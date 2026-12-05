import { useState } from "react";
import { Inbox } from "@/components/inbox";
import { caseFiles, type Urgency } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { FileNote, TrailList } from "./frame";

const urgencyCopy: { id: Urgency; label: string }[] = [
  { id: "soon", label: "Needs attention soon" },
  { id: "later", label: "Can wait its turn" },
  { id: "watch", label: "Keep an eye on it" },
];

export function InspectorView() {
  const live = usePortal((state) => state.live);
  const setUrgency = usePortal((state) => state.setUrgency);
  const setNote = usePortal((state) => state.setNote);
  const passToEngineer = usePortal((state) => state.passToEngineer);
  const waiting = caseFiles.filter((item) => live[item.id]?.stage === "with_inspector");
  const [openId, setOpenId] = useState(waiting[0]?.id ?? "after-the-flood");
  const [tab, setTab] = useState<"reports" | "flags">("reports");
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];

  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setTab("reports")}
          className={`h-11 rounded-full border px-4 text-sm ${
            tab === "reports" ? "border-navy bg-navy text-on-navy" : "border-line bg-paper"
          }`}
        >
          Reports
        </button>
        <button
          type="button"
          onClick={() => setTab("flags")}
          className={`h-11 rounded-full border px-4 text-sm ${
            tab === "flags" ? "border-navy bg-navy text-on-navy" : "border-line bg-paper"
          }`}
        >
          All flags
        </button>
      </div>
      {tab === "flags" ? (
        <Inbox embedded />
      ) : (
    <div className="grid gap-6 lg:grid-cols-[16rem_1fr]">
      <aside className="min-w-0">
        <h2 className="font-serif text-2xl text-navy">Reports to check</h2>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          Read the line. Correct it if the words are wrong. Then pass it to James.
        </p>
        <div className="mt-4 grid gap-2">
          {caseFiles.map((item) => {
            const stage = live[item.id]?.stage;
            const here = stage === "with_inspector";
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setOpenId(item.id)}
                className={`rounded-xl border px-3 py-3 text-left ${
                  item.id === openId ? "border-navy bg-card" : "border-line bg-paper"
                }`}
              >
                <span className="block text-sm font-semibold">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs text-muted">
                  {here ? "Waiting on you" : "Already moved on"}
                </span>
              </button>
            );
          })}
        </div>
      </aside>

      <article className="min-w-0 rounded-card border border-line bg-card p-5 sm:p-6">
        <p className="text-sm text-muted">
          {file.place} · {file.street}
        </p>
        <h3 className="mt-2 font-serif text-3xl leading-tight text-navy">{file.headline}</h3>
        <FileNote file={file.file} />

        <div className="mt-6 rounded-xl border border-line bg-paper p-4">
          <p className="text-xs font-medium uppercase tracking-wide text-muted">The page</p>
          <p className="mt-2 text-sm">{file.report.heading}</p>
          <p className="mt-2 text-sm leading-relaxed">{file.report.body}</p>
          <p className="mt-3 rounded-lg bg-urgent-bg px-3 py-2 text-sm text-urgent">{file.report.marked}</p>
        </div>

        {file.rule ? <p className="mt-4 text-sm leading-relaxed">{file.rule}</p> : null}

        <fieldset className="mt-6">
          <legend className="text-sm font-medium">How urgent is this, in your judgment?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {urgencyCopy.map((choice) => (
              <button
                key={choice.id}
                type="button"
                onClick={() => setUrgency(file.id, choice.id)}
                className={`h-11 rounded-full border px-4 text-sm ${
                  state?.urgency === choice.id ? "border-navy bg-navy text-on-navy" : "border-line bg-paper"
                }`}
              >
                {choice.label}
              </button>
            ))}
          </div>
        </fieldset>

        <label className="mt-4 block text-sm font-medium" htmlFor="inspector-note">
          Your note
        </label>
        <textarea
          id="inspector-note"
          value={state?.note ?? ""}
          onChange={(event) => setNote(file.id, event.target.value)}
          rows={3}
          className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-2 text-sm"
          placeholder="What should James know that the page does not say?"
        />

        {state?.stage === "with_inspector" ? (
          <button
            type="button"
            onClick={() => passToEngineer(file.id)}
            className="mt-4 h-12 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass"
          >
            Pass this to the working engineer
          </button>
        ) : (
          <p className="mt-4 text-sm text-ok">This one has already left your desk.</p>
        )}
        <TrailList items={state?.trail ?? []} />
      </article>
    </div>
      )}
    </div>
  );
}
