import { useState } from "react";
import { caseFiles } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { FileNote, TrailList } from "./frame";

export function ManagerView() {
  const live = usePortal((state) => state.live);
  const decide = usePortal((state) => state.decide);
  const waiting = caseFiles.filter((item) => live[item.id]?.stage === "with_manager");
  const [openId, setOpenId] = useState(waiting[0]?.id ?? "footing-washout");
  const [mode, setMode] = useState<"none" | "deny" | "condition">("none");
  const [text, setText] = useState("");
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];
  const onDesk = state?.stage === "with_manager";

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_18rem]">
      <article className="min-w-0 rounded-card border border-line bg-card p-5 sm:p-6">
        <p className="text-sm text-muted">
          {file.place} · {file.street}
        </p>
        <h2 className="mt-2 font-serif text-3xl leading-tight text-navy">{file.headline}</h2>
        <FileNote file={file.file} />

        <section className="mt-6">
          <h3 className="text-xs font-medium uppercase tracking-wide text-muted">What they want</h3>
          <p className="mt-2 text-sm leading-relaxed">{state?.plan || file.ask}</p>
        </section>
        <section className="mt-5">
          <h3 className="text-xs font-medium uppercase tracking-wide text-muted">Why</h3>
          <p className="mt-2 text-sm leading-relaxed">{file.why}</p>
        </section>
        <section className="mt-5">
          <h3 className="text-xs font-medium uppercase tracking-wide text-muted">Money</h3>
          {file.money.map((line) => (
            <p key={line.what} className="mt-2 text-sm leading-relaxed">
              <span className="font-medium">{line.what}. </span>
              {line.price}. {line.missing}
              <span className="mt-1 block text-xs text-muted">{file.source}</span>
            </p>
          ))}
        </section>
        <section className="mt-5">
          <h3 className="text-xs font-medium uppercase tracking-wide text-muted">People</h3>
          <p className="mt-2 text-sm leading-relaxed">{file.crew}</p>
          <p className="mt-1 text-sm text-muted">{file.when}</p>
        </section>

        <div className="mt-6 rounded-xl border border-line bg-paper p-4">
          <p className="text-xs font-medium uppercase tracking-wide text-muted">The page</p>
          <p className="mt-2 text-sm">{file.report.heading}</p>
          <p className="mt-2 text-sm leading-relaxed">{file.report.body}</p>
          <p className="mt-3 text-sm text-urgent">{file.report.marked}</p>
          {file.rule ? <p className="mt-3 text-sm leading-relaxed text-muted">{file.rule}</p> : null}
        </div>

        {onDesk ? (
          <div className="mt-6 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => decide(file.id, "approve", "")}
              className="h-12 rounded-lg bg-ok px-4 text-sm font-semibold text-ok-bg"
            >
              Approve
            </button>
            <button
              type="button"
              onClick={() => setMode(mode === "deny" ? "none" : "deny")}
              className="h-12 rounded-lg border border-line bg-paper px-4 text-sm font-semibold"
            >
              Deny
            </button>
            <button
              type="button"
              onClick={() => setMode(mode === "condition" ? "none" : "condition")}
              className="h-12 rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass"
            >
              Approve with a condition
            </button>
          </div>
        ) : (
          <p className="mt-6 text-sm text-muted">
            {state?.stage === "approved"
              ? "You approved this. Harborline can see it if it was shared."
              : state?.stage === "needs_changes"
                ? "Back with James, under your limit."
                : state?.stage === "sent_back"
                  ? "You sent this back."
                  : "Not on your desk yet."}
          </p>
        )}

        {onDesk && mode !== "none" ? (
          <form
            className="mt-4"
            onSubmit={(event) => {
              event.preventDefault();
              decide(file.id, mode === "deny" ? "deny" : "condition", text);
              setText("");
              setMode("none");
            }}
          >
            <label className="text-sm font-medium" htmlFor="decision">
              {mode === "deny" ? "Why are you sending it back?" : "What limit do you want?"}
            </label>
            <input
              id="decision"
              value={text}
              onChange={(event) => setText(event.target.value)}
              className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-3 text-sm"
              placeholder={mode === "deny" ? "Need a measured quantity first" : "One crew, two days"}
            />
            <button type="submit" className="mt-3 h-11 rounded-lg bg-navy px-4 text-sm font-semibold text-on-navy">
              {mode === "deny" ? "Send it back" : "Send the limit to James"}
            </button>
          </form>
        ) : null}

        <TrailList items={state?.trail ?? []} />
      </article>

      <aside className="order-first min-w-0 lg:order-last">
        <h2 className="font-serif text-xl text-navy">Waiting on you</h2>
        <div className="mt-3 grid gap-2">
          {waiting.length === 0 ? (
            <p className="text-sm leading-relaxed text-muted">Nothing new. When James sends a plan, it shows up here.</p>
          ) : (
            waiting.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setOpenId(item.id);
                  setMode("none");
                }}
                className={`rounded-xl border px-3 py-3 text-left ${
                  item.id === openId ? "border-navy bg-card" : "border-line bg-paper"
                }`}
              >
                <span className="block text-xs font-medium text-brass">James passed this. Have a look.</span>
                <span className="mt-1 block text-sm font-semibold">
                  {item.place}, {item.street}
                </span>
                <span className="mt-1 block text-xs leading-relaxed text-muted">{item.headline}</span>
              </button>
            ))
          )}
        </div>
      </aside>
    </div>
  );
}
