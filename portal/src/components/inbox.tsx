import { useEffect, useMemo, useState } from "react";
import { Check, Download, RotateCcw, X } from "lucide-react";
import rawFlags from "@/data/flags.json";

type Evidence = {
  kind: string;
  source: string;
  quote: string;
  page: number | null;
  detail?: string;
};

type Flag = {
  id: string;
  check: string;
  rank: number;
  bdept: string;
  structure_number: string;
  town: string;
  facility: string;
  report_file: string;
  inspection_date: string;
  inspection_type: string;
  title: string;
  summary: string;
  suggested_action: string;
  bid_item: string;
  bid_price: string | number;
  bid_source: string;
  suggested_crew: string;
  district: string;
  status: string;
  evidence: Evidence[];
  estimate_low: number | null;
  estimate_high: number | null;
  estimate_note: string;
};

type Decision = "approved" | "dismissed" | "reinspect";

const FLAGS = rawFlags as Flag[];
const STORAGE_KEY = "bridgeops-decisions";

const CHECKS: { id: string; label: string }[] = [
  { id: "ALL", label: "All" },
  { id: "RATING_CONFLICT", label: "Rating conflict" },
  { id: "SEVERITY_MISMATCH", label: "Severity" },
  { id: "ASAP_NO_WORK_ORDER", label: "No work order" },
  { id: "FLOOD_NO_FOLLOWUP", label: "Flood" },
  { id: "DEFERRED_URGENT", label: "Deferred urgent" },
  { id: "FAST_DETERIORATION", label: "Getting worse" },
];

const CHECK_LABEL: Record<string, string> = {
  RATING_CONFLICT: "Rating conflict",
  SEVERITY_MISMATCH: "Severity mismatch",
  ASAP_NO_WORK_ORDER: "No work order",
  FLOOD_NO_FOLLOWUP: "Flood, no follow-up",
  DEFERRED_URGENT: "Deferred urgent",
  FAST_DETERIORATION: "Getting worse",
};

const EVIDENCE_LABEL: Record<string, string> = {
  report_quote: "Report",
  handbook_rule: "Handbook",
  nbi_rating: "Official rating",
  data_row: "Record",
  handbook: "Handbook",
  work_order: "Work order",
  storm_event: "NOAA storm",
};

const DESKS: { id: string; label: string; checks: string[] | null }[] = [
  { id: "all", label: "All desks", checks: null },
  { id: "inspector", label: "Inspection", checks: ["RATING_CONFLICT"] },
  { id: "engineer", label: "Working engineer", checks: ["SEVERITY_MISMATCH", "ASAP_NO_WORK_ORDER"] },
  { id: "manager", label: "Manager", checks: ["FLOOD_NO_FOLLOWUP", "DEFERRED_URGENT", "FAST_DETERIORATION"] },
];

export function flagsForFile(name: string) {
  const base = name.split(/[/\\]/).pop()?.toLowerCase() ?? "";
  if (!base) return [];
  return FLAGS.filter((flag) => flag.report_file.toLowerCase().endsWith(base));
}

const EXAMPLES = [
  { id: "becket", label: "Becket undermining", bdept: "B-03-052", check: "SEVERITY_MISMATCH" },
  { id: "rating", label: "B-16-117 rating clash", bdept: "B-16-117", check: "RATING_CONFLICT" },
  { id: "winter", label: "Winter-deferred shoring", bdept: "B-16-107", check: "DEFERRED_URGENT" },
];

function dollars(value: number) {
  return value.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
}

function findExample(example: (typeof EXAMPLES)[number]) {
  return FLAGS.find((flag) => flag.bdept === example.bdept && flag.check === example.check) ?? FLAGS[0];
}

export function Inbox({ embedded = false }: { embedded?: boolean }) {
  const [filter, setFilter] = useState("ALL");
  const [desk, setDesk] = useState("all");
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState(FLAGS[0]?.id ?? "");
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) setDecisions(JSON.parse(saved) as Record<string, Decision>);
    } catch {
      /* keep empty */
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (!ready) return;
    localStorage.setItem(STORAGE_KEY, JSON.stringify(decisions));
  }, [decisions, ready]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    const allowed = DESKS.find((item) => item.id === desk)?.checks;
    return FLAGS.filter((flag) => {
      if (allowed && !allowed.includes(flag.check)) return false;
      if (filter !== "ALL" && flag.check !== filter) return false;
      if (!q) return true;
      return (
        flag.bdept.toLowerCase().includes(q) ||
        flag.town.toLowerCase().includes(q) ||
        flag.title.toLowerCase().includes(q) ||
        flag.structure_number.toLowerCase().includes(q)
      );
    });
  }, [filter, query, desk]);

  const selected = FLAGS.find((flag) => flag.id === selectedId) ?? visible[0] ?? FLAGS[0];
  const counts = useMemo(() => {
    const tally: Record<string, number> = {};
    for (const flag of FLAGS) tally[flag.check] = (tally[flag.check] ?? 0) + 1;
    return tally;
  }, []);
  const openCount = FLAGS.filter((flag) => !decisions[flag.id]).length;
  const approved = FLAGS.filter((flag) => decisions[flag.id] === "approved");

  function decide(id: string, decision: Decision) {
    setDecisions((current) => ({ ...current, [id]: decision }));
  }

  function exportCsv() {
    const header = [
      "draft_id",
      "bdept",
      "town",
      "structure_number",
      "check",
      "decision",
      "suggested_action",
      "bid_item",
      "bid_price",
      "bid_source",
      "suggested_crew",
      "evidence",
    ];
    const rows = approved.map((flag) => [
      `DRAFT-${flag.id}`,
      flag.bdept,
      flag.town,
      flag.structure_number,
      flag.check,
      "approved",
      flag.suggested_action,
      flag.bid_item,
      flag.bid_price,
      flag.bid_source,
      flag.suggested_crew,
      flag.evidence.map((item) => item.quote).join(" || "),
    ]);
    const csv = [header, ...rows]
      .map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "bridgeops-draft-work-orders.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className={embedded ? "min-w-0" : "min-h-screen overflow-x-hidden bg-paper text-ink"}>
      {embedded ? null : (
      <header className="border-b border-line px-4 py-5 sm:px-8">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-xs font-medium uppercase tracking-[0.18em] text-muted">MassDOT bridges · QC inbox</p>
            <h1 className="mt-1 font-serif text-3xl font-medium tracking-tight sm:text-4xl">BridgeOps</h1>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-muted">
              {FLAGS.length} flags from the reports. The agent only proposes. A person approves, dismisses, or sends it back.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <p className="text-sm text-muted">
              <span className="font-medium text-ink">{openCount}</span> still open ·{" "}
              <span className="font-medium text-ink">{approved.length}</span> draft orders
            </p>
            <button
              type="button"
              onClick={exportCsv}
              disabled={approved.length === 0}
              className="inline-flex min-h-11 items-center gap-2 rounded-full bg-ink px-4 text-sm font-medium text-paper disabled:opacity-40"
            >
              <Download className="size-4" aria-hidden />
              Export CSV
            </button>
          </div>
        </div>
      </header>
      )}

      <div className={embedded ? "grid gap-6 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]" : "mx-auto grid max-w-6xl gap-6 px-4 py-5 sm:px-8 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]"}>
        <section className="min-w-0">
          <div className="mb-3 flex flex-wrap gap-2">
            {EXAMPLES.map((example) => (
              <button
                key={example.id}
                type="button"
                onClick={() => {
                  const flag = findExample(example);
                  setFilter("ALL");
                  setSelectedId(flag.id);
                }}
                className="min-h-11 rounded-full border border-line bg-card px-3 text-left text-xs font-medium"
              >
                {example.label}
              </button>
            ))}
          </div>
          <label className="mb-3 block">
            <span className="sr-only">Search bridges</span>
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search bridge, town, or finding"
              className="min-h-11 w-full rounded-card border border-line bg-card px-3 text-sm outline-none"
            />
          </label>
          <div className="mb-3 flex max-w-full gap-2 overflow-x-auto pb-1">
            {DESKS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setDesk(item.id)}
                className={`min-h-11 shrink-0 rounded-full px-3 text-xs font-medium ${
                  desk === item.id ? "bg-brass text-on-brass" : "border border-line bg-card text-ink"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
          <div className="mb-3 flex max-w-full gap-2 overflow-x-auto pb-1">
            {CHECKS.map((check) => {
              const active = filter === check.id;
              const count = check.id === "ALL" ? FLAGS.length : (counts[check.id] ?? 0);
              return (
                <button
                  key={check.id}
                  type="button"
                  onClick={() => setFilter(check.id)}
                  className={`min-h-11 shrink-0 rounded-full px-3 text-xs font-medium ${
                    active ? "bg-ink text-paper" : "border border-line bg-card text-ink"
                  }`}
                >
                  {check.label} {count}
                </button>
              );
            })}
          </div>
          <ul className="max-h-[70vh] space-y-2 overflow-auto pr-1">
            {visible.map((flag) => {
              const decision = decisions[flag.id];
              const active = flag.id === selected.id;
              return (
                <li key={flag.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedId(flag.id)}
                    className={`w-full rounded-card border px-3 py-3 text-left ${
                      active ? "border-ink bg-card" : "border-line bg-card"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium uppercase tracking-wide text-flag">
                        {CHECK_LABEL[flag.check] ?? flag.check}
                      </span>
                      {decision ? (
                        <span className="text-xs text-muted">{decision}</span>
                      ) : (
                        <span className="text-xs text-muted">{flag.bdept}</span>
                      )}
                    </div>
                    <p className="mt-1 text-sm font-medium leading-snug">{flag.title}</p>
                    <p className="mt-1 text-xs text-muted">
                      {flag.town} · {flag.bdept}
                      {flag.inspection_date ? ` · ${flag.inspection_date}` : ""}
                    </p>
                  </button>
                </li>
              );
            })}
            {visible.length === 0 ? <li className="text-sm text-muted">Nothing in this filter.</li> : null}
          </ul>
        </section>

        <article className="min-w-0 rounded-card border border-line bg-card p-4 sm:p-6">
          <p className="text-xs font-medium uppercase tracking-[0.16em] text-flag">
            {CHECK_LABEL[selected.check] ?? selected.check}
          </p>
          <h2 className="mt-2 font-serif text-2xl font-medium leading-tight sm:text-3xl">{selected.title}</h2>
          <p className="mt-2 break-words text-sm text-muted">
            {selected.town}
            {selected.facility ? ` · ${selected.facility}` : ""} · {selected.bdept} · {selected.structure_number}
          </p>
          <p className="mt-4 break-words text-sm leading-relaxed">{selected.summary}</p>

          <h3 className="mt-6 text-xs font-medium uppercase tracking-[0.16em] text-muted">Evidence</h3>
          <ul className="mt-3 space-y-3">
            {selected.evidence.map((item, index) => (
              <li key={`${item.kind}-${index}`} className="rounded-card border border-line bg-paper p-3">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  {EVIDENCE_LABEL[item.kind] ?? item.kind}
                  {item.page ? ` · page ${item.page}` : ""}
                </p>
                <p className="mt-1 break-all text-xs text-muted">{item.source}</p>
                <p className="mt-2 break-words text-sm leading-relaxed">{item.quote}</p>
              </li>
            ))}
          </ul>

          {selected.suggested_action ? (
            <div className="mt-6 border-t border-line pt-4">
              <h3 className="text-xs font-medium uppercase tracking-[0.16em] text-muted">If you approve</h3>
              <p className="mt-2 text-sm leading-relaxed">{selected.suggested_action}</p>
              <p className="mt-3 text-sm leading-relaxed">
                {typeof selected.estimate_low === "number" && typeof selected.estimate_high === "number" ? (
                  <span className="font-medium">
                    {dollars(selected.estimate_low)} – {dollars(selected.estimate_high)}.{" "}
                  </span>
                ) : (
                  <span className="font-medium">No dollar total. </span>
                )}
                {selected.estimate_note}
              </p>
              {selected.bid_source ? <p className="mt-1 text-xs text-muted">Price from {selected.bid_source}</p> : null}
              {selected.suggested_crew ? (
                <p className="mt-1 text-sm">
                  Suggested crew <span className="font-medium">{selected.suggested_crew}</span>
                </p>
              ) : null}
              {decisions[selected.id] === "approved" ? (
                <p className="mt-3 text-sm font-medium">Draft {`DRAFT-${selected.id}`} is in the export.</p>
              ) : null}
            </div>
          ) : null}

          <div className="mt-6 flex flex-col gap-2 sm:flex-row">
            <button
              type="button"
              onClick={() => decide(selected.id, "approved")}
              className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-full bg-ink px-4 text-sm font-medium text-paper"
            >
              <Check className="size-4" aria-hidden />
              Approve
            </button>
            <button
              type="button"
              onClick={() => decide(selected.id, "dismissed")}
              className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-full border border-line bg-card px-4 text-sm font-medium"
            >
              <X className="size-4" aria-hidden />
              Dismiss
            </button>
            <button
              type="button"
              onClick={() => decide(selected.id, "reinspect")}
              className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-full border border-flag px-4 text-sm font-medium text-flag"
            >
              <RotateCcw className="size-4" aria-hidden />
              Re-inspect
            </button>
          </div>
        </article>
      </div>
    </div>
  );
}
