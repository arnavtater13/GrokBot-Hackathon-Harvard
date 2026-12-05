import { caseFiles, type CaseFile } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { FileNote } from "./frame";

function releasedSeverity(item: CaseFile) {
  if (item.report.marked.toLowerCase().includes("minor")) {
    return "Serious. The report’s “minor” was corrected before this was released.";
  }
  return item.report.marked;
}

export function ContractorView() {
  const live = usePortal((state) => state.live);
  const shared = caseFiles.filter((item) => live[item.id]?.stage === "approved");

  return (
    <div className="min-w-0">
      <p className="text-sm font-medium text-brass">Outside access</p>
      <h2 className="mt-2 font-serif text-3xl text-navy">Jobs released to you</h2>
      <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted">
        You do not see reports still being checked, plans Ruth has not approved, or other bridges.
      </p>
      <div className="mt-6 grid gap-4">
        {shared.length === 0 ? (
          <p className="rounded-card border border-line bg-card p-5 text-sm">Nothing has been shared with you yet.</p>
        ) : (
          shared.map((item) => (
            <article key={item.id} className="rounded-card border border-line bg-card p-5">
              <p className="text-sm text-muted">
                {item.place} · {item.street}
              </p>
              <h3 className="mt-2 font-serif text-2xl text-navy">{item.ask}</h3>
              <p className="mt-3 text-sm leading-relaxed">{item.report.body}</p>
              <p className="mt-2 text-sm">{releasedSeverity(item)}</p>
              <p className="mt-4 text-sm leading-relaxed">
                {item.money[0]?.what}: {item.money[0]?.price}. {item.money[0]?.missing}
              </p>
              <p className="mt-2 text-sm">{item.crew}</p>
              <FileNote file={item.file} />
            </article>
          ))
        )}
      </div>
    </div>
  );
}
