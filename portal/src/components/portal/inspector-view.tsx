import { useEffect, useState } from "react";
import { Inbox, flagsForFile } from "@/components/inbox";
import { caseFiles, stageLabel } from "@/data/cases";
import { rateFeature } from "@/data/bridges";
import { usePortal } from "@/lib/portal-store";
import { Well } from "./black-hole";
import { FileNote, meterColor } from "./frame";

type Meter = { name: string; value: number; made?: boolean };

const SEED: Record<string, number[]> = {
  "footing-washout": [8, 7, 8, 8],
  "two-inspections-disagree": [7, 6, 7, 6],
  "winter-shoring": [8, 8, 5, 8],
  "after-the-flood": [5, 5, 4, 5],
  "route-43-washout": [6, 6, 5, 7],
};

export function InspectorView() {
  const live = usePortal((state) => state.live);
  const setNote = usePortal((state) => state.setNote);
  const passToEngineer = usePortal((state) => state.passToEngineer);
  const [openId, setOpenId] = useState("after-the-flood");
  const [paper, setPaper] = useState("");
  const [inWell, setInWell] = useState("after-the-flood");
  const [extraName, setExtraName] = useState("");
  const [meters, setMeters] = useState<Meter[]>(seed("after-the-flood"));
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];

  useEffect(() => {
    setMeters(seed(openId));
  }, [openId]);

  function putInWell(id: string) {
    setOpenId(id);
    setInWell(id);
  }

  function send() {
    const comments = state?.note.trim() ?? "";
    const line = [
      `Summary: ${file.headline}`,
      file.report.marked,
      meters.map((item) => `${item.name} ${item.value} out of 10`).join(". "),
      comments ? `Additional comments: ${comments}` : "",
      paper ? `Paper: ${paper}` : "",
    ]
      .filter(Boolean)
      .join(". ");
    setNote(file.id, line);
    if (state?.stage === "with_inspector") passToEngineer(file.id);
  }

  return (
    <div className="space-y-4">
      <Well
        heard={paper ? `Paper: ${paper}` : ""}
        onFile={(name) => {
          setPaper(name);
          const hit = caseFiles.find((item) => name.toUpperCase().includes(item.file));
          if (hit) putInWell(hit.id);
        }}
        onProject={putInWell}
      />
      <div className="grid items-start gap-4 xl:grid-cols-[16rem_minmax(0,1fr)_16rem]">
        <aside className="rounded-2xl border border-line bg-card p-4">
          <h2 className="font-serif text-2xl uppercase leading-none">Additional comments</h2>
          <p className="mt-2 text-sm text-muted">For the working engineer, on this project only.</p>
          <p className="mt-2 text-xs text-brass">
            {file.place}, {file.street}
          </p>
          <textarea
            value={state?.note ?? ""}
            onChange={(event) => setNote(file.id, event.target.value)}
            rows={6}
            className="mt-3 w-full rounded-lg border border-line bg-[#071422] px-3 py-2 text-sm"
            placeholder="Anything the page does not already say."
          />
          <button type="button" onClick={send} className="mt-3 h-11 w-full rounded-lg bg-brass text-sm font-semibold text-on-brass">
            {state?.stage === "with_inspector" ? "Send this report" : "Update the comments"}
          </button>
        </aside>

        <article className="rounded-2xl border border-line bg-card p-5">
          {inWell === file.id ? (
            <p className="text-xs uppercase tracking-[0.16em] text-brass">Summarized from the well</p>
          ) : null}
          <h2 className="mt-1 font-serif text-4xl uppercase leading-none">{file.headline}</h2>
          <p className="mt-2 text-sm text-muted">
            {file.place} · {file.street}
          </p>
          <FileNote file={file.file} />
          <div className="mt-4 rounded-xl border border-line bg-[#071422] p-4">
            <p className="text-sm text-brass">{file.report.heading}</p>
            <p className="mt-2 text-sm leading-relaxed">{file.why}</p>
            <p className="mt-3 text-sm leading-relaxed">{file.report.body}</p>
            <p className="mt-3 text-sm leading-relaxed">{file.ask}</p>
            <p className="mt-2 text-sm text-muted">{file.when}</p>
            <p className="mt-1 text-sm text-muted">{file.crew}</p>
            <p className="mt-3 text-sm text-urgent">{file.report.marked}</p>
          </div>
          {file.rule ? <p className="mt-3 text-sm leading-relaxed text-muted">{file.rule}</p> : null}
          {paper ? <ReportMatch name={paper} /> : null}
          {state?.statusNote ? (
            <p className="mt-4 rounded-xl border border-brass/40 bg-[#071422] px-3 py-3 text-sm">
              From the working engineer: {state.statusNote}
            </p>
          ) : null}
          <div className="mt-4 grid gap-3">
            {meters.map((meter) => (
              <label key={meter.name} className="block">
                <span className="flex items-baseline justify-between text-sm">
                  <span>
                    {meter.name}
                    {meter.made ? <span className="ml-2 text-xs text-muted">first read</span> : null}
                  </span>
                  <span className={`font-serif text-2xl ${meterColor(meter.value)}`}>{meter.value} out of 10</span>
                </span>
                <input
                  type="range"
                  min={1}
                  max={10}
                  value={meter.value}
                  onChange={(event) => setMeters((current) => current.map((item) => (item.name === meter.name ? { ...item, value: Number(event.target.value) } : item)))}
                  className="mt-1 w-full accent-[#f9cf51]"
                />
              </label>
            ))}
          </div>
          <form
            className="mt-4 flex gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              const name = extraName.trim();
              if (!name) return;
              setMeters((current) => [...current.filter((item) => item.name.toLowerCase() !== name.toLowerCase()), { name, value: rateFeature(name), made: true }]);
              setExtraName("");
            }}
          >
            <input
              value={extraName}
              onChange={(event) => setExtraName(event.target.value)}
              placeholder="Add a feature"
              className="h-10 min-w-0 flex-1 rounded-full border border-line bg-[#071422] px-3 text-sm"
            />
            <button type="submit" className="h-10 rounded-full border border-line px-3 text-sm">
              Add
            </button>
          </form>
        </article>

        <aside>
          <h2 className="font-serif text-2xl uppercase">Passed on</h2>
          <div className="mt-2 grid gap-2">
            {caseFiles
              .filter((item) => live[item.id]?.stage !== "with_inspector")
              .map((item) => {
                const itemState = live[item.id];
                const note = itemState?.statusNote ?? "";
                const delayed = note.startsWith("Delayed") || itemState?.stage === "sent_back" || itemState?.stage === "needs_changes";
                const moving = note.startsWith("In progress") || itemState?.stage === "approved";
                const dot = delayed ? "bg-[#ff5d73]" : moving ? "bg-[#3dde8b]" : "bg-brass";
                return (
                  <button key={item.id} type="button" onClick={() => setOpenId(item.id)} className="rounded-xl border border-line bg-card px-3 py-3 text-left">
                    <span className="flex items-center gap-2 text-sm font-semibold">
                      <span className={`h-2.5 w-2.5 rounded-full ${dot}`} />
                      {item.place}, {item.street}
                    </span>
                    <span className="mt-1 block text-xs text-muted">{note || (itemState ? stageLabel(itemState.stage) : "")}</span>
                  </button>
                );
              })}
          </div>
          <h2 className="mt-4 font-serif text-2xl uppercase">On this desk</h2>
          <div className="mt-2 grid gap-2">
            {caseFiles
              .filter((item) => live[item.id]?.stage === "with_inspector")
              .map((item) => (
                <button key={item.id} type="button" draggable onDragStart={(event) => event.dataTransfer.setData("application/x-project", item.id)} onClick={() => putInWell(item.id)} className="rounded-xl border border-line bg-card px-3 py-3 text-left">
                  <span className="block text-sm font-semibold">
                    {item.place}, {item.street}
                  </span>
                  <span className="mt-1 block text-xs text-muted">{item.headline}</span>
                </button>
              ))}
          </div>
        </aside>
      </div>
      <section className="rounded-2xl border border-line bg-card p-4">
        <h2 className="font-serif text-2xl uppercase">Flag list</h2>
        <div className="mt-3">
          <Inbox embedded />
        </div>
      </section>
    </div>
  );
}

function ReportMatch({ name }: { name: string }) {
  const flags = flagsForFile(name);
  if (!flags.length) return <p className="mt-4 text-sm text-urgent">This report isn't in the batch yet.</p>;
  const first = flags[0];
  return (
    <section className="mt-4 rounded-xl border border-line bg-[#071422] p-4">
      <p className="text-sm font-semibold">
        {first.bdept} · {first.town} · {first.inspection_date} · {flags.length} {flags.length === 1 ? "flag" : "flags"}
      </p>
      <div className="mt-3 grid gap-3">
        {flags.map((flag) => (
          <article key={flag.id}>
            <p className="text-xs uppercase tracking-wide text-brass">{flag.check}</p>
            <p className="mt-1 text-sm">{flag.title}</p>
            <ul className="mt-2 space-y-1">
              {flag.evidence.map((item, index) => (
                <li key={`${flag.id}-${index}`} className="text-xs leading-relaxed text-muted">
                  “{item.quote}” — {item.source}
                  {item.page ? `, page ${item.page}` : ""}
                </li>
              ))}
            </ul>
          </article>
        ))}
      </div>
    </section>
  );
}

function seed(id: string): Meter[] {
  const values = SEED[id] ?? [5, 5, 5, 5];
  return [
    { name: "Risk", value: values[0] },
    { name: "Safety", value: values[1] },
    { name: "Observations", value: values[2] },
    { name: "Severity", value: values[3] },
  ];
}
