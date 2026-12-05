import { useEffect, useState } from "react";
import { stageLabel } from "@/data/cases";
import { jobById, jobsByScore, rateFeature, type BridgeJob } from "@/data/bridges";
import { usePortal } from "@/lib/portal-store";
import { matchSpeech, Well } from "./black-hole";
import { FileNote, meterColor } from "./frame";

type Meter = { name: string; value: number; made?: boolean };

const STARTERS = ["Risk", "Safety", "Observations", "Severity"] as const;

export function InspectorView() {
  const live = usePortal((state) => state.live);
  const setNote = usePortal((state) => state.setNote);
  const passToEngineer = usePortal((state) => state.passToEngineer);
  const [openId, setOpenId] = useState("after-the-flood");
  const [paper, setPaper] = useState("");
  const [extra, setExtra] = useState("");
  const [meters, setMeters] = useState<Meter[]>([]);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const job = jobById(openId);
  const state = job.story ? live[job.id] : undefined;
  const passed = jobsByScore.filter((item) => (item.story ? live[item.id]?.stage !== "with_inspector" : item.rating > 4)).slice(0, 10);
  const here = jobsByScore.filter((item) => item.rating <= 4).slice(0, 8);

  useEffect(() => {
    setMeters(seed(job));
  }, [job]);

  function setValue(name: string, value: number) {
    setMeters((current) => current.map((item) => (item.name === name ? { ...item, value } : item)));
  }

  function addFeature() {
    const name = extra.trim();
    if (!name) return;
    setMeters((current) => [...current.filter((item) => item.name.toLowerCase() !== name.toLowerCase()), { name, value: rateFeature(name), made: true }]);
    setExtra("");
  }

  function send() {
    const line = [
      meters.map((item) => `${item.name} ${item.value}/10`).join(", "),
      paper ? `Paper in the well: ${paper}.` : "",
      notes[job.id]?.trim() ?? "",
    ]
      .filter(Boolean)
      .join(". ");
    if (job.story) {
      setNote(job.id, line);
      passToEngineer(job.id);
    }
    setNotes((current) => ({ ...current, [job.id]: "" }));
  }

  return (
    <div className="flex h-full min-h-0 flex-col gap-3">
      <Well
        heard={paper ? `Paper: ${paper}` : ""}
        onFile={setPaper}
        onProject={setOpenId}
        onHeard={(text) => {
          const hit = matchSpeech(text);
          if (hit) setOpenId(hit.id);
        }}
      />
      <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[16rem_minmax(0,1fr)_16rem]">
        <aside className="min-h-0 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/90 p-4">
          <h2 className="font-serif text-2xl uppercase leading-none">Note to the working engineer</h2>
          <p className="mt-2 text-xs text-muted">
            {job.place}, {job.street}
          </p>
          <textarea
            value={job.story ? (state?.note ?? "") : (notes[job.id] ?? "")}
            onChange={(event) => {
              if (job.story) setNote(job.id, event.target.value);
              else setNotes((current) => ({ ...current, [job.id]: event.target.value }));
            }}
            rows={5}
            className="mt-3 w-full rounded-lg border border-[#1d4e73] bg-[#071422] px-3 py-2 text-sm"
            placeholder="What you saw that the page does not say."
          />
          <button type="button" onClick={send} className="mt-3 h-11 w-full rounded-full bg-brass text-sm font-semibold text-on-brass">
            Send this report
          </button>
        </aside>
        <article className="min-h-0 overflow-y-auto rounded-2xl border border-[#1d4e73] bg-card/90 p-4">
          <h2 className="font-serif text-4xl uppercase leading-none">{job.place}</h2>
          <p className="mt-1 text-sm text-muted">
            {job.street} · {job.headline}
          </p>
          <FileNote file={job.bdept} />
          <p className="mt-3 text-sm leading-relaxed">{job.detail}</p>
          <div className="mt-4 grid gap-3">
            {meters.map((meter) => (
              <label key={meter.name} className="block">
                <span className="flex items-baseline justify-between text-sm">
                  <span>
                    {meter.name}
                    {meter.made ? <span className="ml-2 text-xs text-muted">read by the well</span> : null}
                  </span>
                  <span className={`font-serif text-2xl ${meterColor(meter.value)}`}>{meter.value}/10</span>
                </span>
                <input
                  type="range"
                  min={1}
                  max={10}
                  value={meter.value}
                  onChange={(event) => setValue(meter.name, Number(event.target.value))}
                  className="mt-1 w-full accent-[#f9cf51]"
                />
              </label>
            ))}
          </div>
          <form
            className="mt-4 flex gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              addFeature();
            }}
          >
            <input
              value={extra}
              onChange={(event) => setExtra(event.target.value)}
              placeholder="Add a feature"
              className="h-10 min-w-0 flex-1 rounded-full border border-[#1d4e73] bg-[#071422] px-3 text-sm"
            />
            <button type="submit" className="h-10 rounded-full border border-[#1d4e73] px-3 text-sm">
              Add
            </button>
          </form>
        </article>
        <aside className="min-h-0 overflow-y-auto">
          <h2 className="font-serif text-2xl uppercase">Passed on</h2>
          <div className="mt-2 grid gap-2">
            {passed.map((item) => (
              <StatusCard key={item.bdept} item={item} status={item.story ? live[item.id]?.statusNote : ""} stage={item.story ? live[item.id]?.stage : undefined} onPick={setOpenId} />
            ))}
          </div>
          <h2 className="mt-4 font-serif text-2xl uppercase">Still here</h2>
          <div className="mt-2 grid gap-2">
            {here.map((item) => (
              <button key={item.bdept} type="button" onClick={() => setOpenId(item.id)} className="rounded-xl border border-[#1d4e73] bg-card px-3 py-2 text-left">
                <span className="block text-sm font-semibold">
                  {item.place}, {item.street}
                </span>
                <span className={`text-xs ${meterColor(item.severity)}`}>Severity {item.severity}/10</span>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </div>
  );
}

function seed(job: BridgeJob): Meter[] {
  return [
    { name: STARTERS[0], value: job.risk },
    { name: STARTERS[1], value: job.safety },
    { name: STARTERS[2], value: job.observations },
    { name: STARTERS[3], value: job.severity },
  ];
}

function StatusCard({
  item,
  status,
  stage,
  onPick,
}: {
  item: BridgeJob;
  status?: string;
  stage?: string;
  onPick: (id: string) => void;
}) {
  const delayed = status === "Delayed" || stage === "sent_back" || stage === "needs_changes";
  const moving = status === "In progress" || stage === "approved";
  const dot = delayed ? "bg-[#ff5d73]" : moving ? "bg-[#3dde8b]" : "bg-brass";
  return (
    <button type="button" onClick={() => onPick(item.id)} className="rounded-xl border border-[#1d4e73] bg-card px-3 py-2 text-left">
      <span className="flex items-center gap-2 text-sm font-semibold">
        <span className={`h-2.5 w-2.5 rounded-full ${dot}`} />
        {item.place}, {item.street}
      </span>
      <span className="mt-1 block text-xs text-muted">{status || (stage ? stageLabel(stage as "approved") : `Rating ${item.rating}`)}</span>
    </button>
  );
}
