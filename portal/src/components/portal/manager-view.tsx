import { useMemo, useState } from "react";
import { caseFiles } from "@/data/cases";
import costs from "@/data/costs.json";
import rawFlags from "@/data/flags.json";
import rawRisk from "@/data/bridge_risk.json";
import statewide from "@/data/statewide_summary.json";
import { usePortal } from "@/lib/portal-store";
import { caseTrail, FileNote, TrailList } from "./frame";

type Flag = {
  id: string;
  title: string;
  summary: string;
  estimate_low: number | null;
  estimate_high: number | null;
  estimate_note: string;
};

type Bridge = {
  bdept: string;
  town: string;
  facility: string;
  district: string;
  open_flags: number;
  lowest_rating: number;
  score: number;
  score_parts: { rating: number; traffic: number; detour: number; scour: number; flags: number };
  flag_ids: string[];
};

const flags = rawFlags as Flag[];
const bridges = (rawRisk as Bridge[]).slice(0, 10);
const byId = new Map(flags.map((flag) => [flag.id, flag]));

const PARTS: { key: keyof Bridge["score_parts"]; label: string }[] = [
  { key: "rating", label: "Condition" },
  { key: "traffic", label: "Traffic" },
  { key: "detour", label: "Detour" },
  { key: "scour", label: "Scour" },
  { key: "flags", label: "Open flags" },
];

function dollars(value: number) {
  return value.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
}

export function ManagerView() {
  const live = usePortal((state) => state.live);
  const decide = usePortal((state) => state.decide);
  const waiting = caseFiles.filter((item) => live[item.id]?.stage === "with_manager");
  const [openId, setOpenId] = useState(waiting[0]?.id ?? "footing-washout");
  const [mode, setMode] = useState<"none" | "deny" | "condition">("none");
  const [text, setText] = useState("");
  const [riskId, setRiskId] = useState(bridges[0]?.bdept ?? "");
  const file = caseFiles.find((item) => item.id === openId) ?? caseFiles[0];
  const state = live[file.id];
  const onDesk = state?.stage === "with_manager";
  const bridge = bridges.find((item) => item.bdept === riskId) ?? bridges[0];
  const bridgeFlags = useMemo(
    () => (bridge ? bridge.flag_ids.map((id) => byId.get(id)).filter((item): item is Flag => Boolean(item)) : []),
    [bridge],
  );

  return (
    <div className="space-y-8">
      <div className="grid gap-6 lg:grid-cols-[1fr_18rem]">
        <article className="min-w-0 rounded-card border border-line bg-card p-5 sm:p-6">
          <p className="text-sm text-muted">
            {file.place} · {file.street}
          </p>
          <h2 className="mt-2 font-serif text-3xl leading-tight text-navy">{file.headline}</h2>
          <FileNote file={file.file} />

          <section className="mt-6">
            <h3 className="text-xs font-medium uppercase tracking-wide text-muted">What they want</h3>
            <p className="mt-2 text-sm leading-relaxed">{file.ask}</p>
          </section>
          {state?.plan ? (
            <section className="mt-5">
              <h3 className="text-xs font-medium uppercase tracking-wide text-muted">James’s plan</h3>
              <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed">{state.plan}</p>
            </section>
          ) : null}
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

          <TrailList items={caseTrail(state)} />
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

      <section className="rounded-card border border-line bg-card p-5">
        <h2 className="font-serif text-2xl text-navy">Riskiest bridges</h2>
        <p className="mt-2 text-sm leading-relaxed">
          Statewide: {statewide.bridges_scanned.toLocaleString("en-US")} bridges scanned.{" "}
          {statewide.flags_by_type.POOR_CURRENT_RATING.toLocaleString("en-US")} rated poor.{" "}
          {statewide.flags_by_type.SCOUR_CRITICAL.toLocaleString("en-US")} scour-critical.
        </p>
        <p className="mt-2 text-sm leading-relaxed text-muted">
          {costs.flags_with_no_estimate} of {costs.total_flags} flags have no dollar total. The report unit and the bid unit do not match.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          {Object.entries(costs.by_district).map(([code, row]) => (
            <div key={code} className="rounded-xl border border-line bg-paper p-3">
              <p className="text-sm font-medium">District {Number(code)}</p>
              <p className="mt-1 text-sm">
                {dollars(row.estimate_low)} – {dollars(row.estimate_high)}
              </p>
              <p className="mt-1 text-xs text-muted">{row.flags_with_estimate} flags with a matching unit</p>
            </div>
          ))}
        </div>
        <ul className="mt-4 space-y-1 text-sm">
          {Object.entries(costs.by_urgency).map(([name, row]) => (
            <li key={name} className="flex flex-wrap justify-between gap-2">
              <span>{name}</span>
              <span className="text-muted">
                {dollars(row.estimate_low)} – {dollars(row.estimate_high)} · {row.flags_with_estimate} flags
              </span>
            </li>
          ))}
        </ul>
        <div className="mt-5 grid gap-4 lg:grid-cols-[16rem_1fr]">
          <div className="grid gap-2">
            {bridges.map((item) => (
              <button
                key={item.bdept}
                type="button"
                onClick={() => setRiskId(item.bdept)}
                className={`rounded-xl border px-3 py-3 text-left ${
                  item.bdept === bridge?.bdept ? "border-navy bg-paper" : "border-line bg-paper"
                }`}
              >
                <span className="block text-sm font-semibold">
                  {item.town}, {item.facility.trim()}
                </span>
                <span className="mt-1 block text-xs text-muted">Score {item.score}</span>
              </button>
            ))}
          </div>
          {bridge ? (
            <div className="min-w-0">
              <p className="text-sm text-muted">
                {bridge.town} · file {bridge.bdept} · score {bridge.score}
              </p>
              <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
                {PARTS.map((part) => (
                  <div key={part.key} className="rounded-lg border border-line bg-paper px-2 py-2">
                    <dt className="text-xs text-muted">{part.label}</dt>
                    <dd className="text-sm font-medium">{bridge.score_parts[part.key]}</dd>
                  </div>
                ))}
              </dl>
              <ul className="mt-4 space-y-2">
                {bridgeFlags.map((flag) => {
                  const ranged = typeof flag.estimate_low === "number" && typeof flag.estimate_high === "number";
                  return (
                    <li key={flag.id} className="text-sm leading-relaxed">
                      <span className="font-medium">{flag.title} </span>
                      {ranged ? (
                        <span>
                          {dollars(flag.estimate_low as number)} – {dollars(flag.estimate_high as number)}.{" "}
                        </span>
                      ) : (
                        <span>No dollar total. </span>
                      )}
                      <span className="text-muted">{flag.estimate_note}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
