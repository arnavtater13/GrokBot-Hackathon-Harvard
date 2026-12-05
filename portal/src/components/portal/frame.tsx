import type { ReactNode } from "react";
import { usePortal } from "@/lib/portal-store";

export function Frame({ children }: { children: ReactNode }) {
  const person = usePortal((state) => state.person);
  const signOut = usePortal((state) => state.signOut);

  return (
    <div className="min-h-screen overflow-x-hidden bg-paper text-ink">
      <header className="border-b border-line bg-[#0c2133]">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="min-w-0">
            <p className="text-[10px] tracking-[0.28em] text-brass">MASSDOT</p>
            <p className="font-serif text-2xl uppercase leading-none">Bridge operations</p>
          </div>
          <p className="hidden truncate text-sm text-muted sm:block">{person ? `${person.name} · ${person.title}` : ""}</p>
          <button type="button" onClick={signOut} className="h-10 shrink-0 rounded-lg border border-line px-3 text-sm">
            Sign out
          </button>
        </div>
      </header>
      <div className="mx-auto max-w-7xl px-4 py-5 sm:px-6">{children}</div>
    </div>
  );
}

export function FileNote({ file }: { file: string }) {
  return <p className="text-xs text-muted">Bridge file {file}</p>;
}

export function caseTrail(state: { note: string; trail: { who: string; what: string }[] } | undefined) {
  if (!state) return [];
  const note = state.note.trim();
  if (!note || state.trail.some((item) => item.what === note)) return state.trail;
  return [{ who: "Elena Varga", what: note }, ...state.trail];
}

export function TrailList({ items }: { items: { who: string; what: string }[] }) {
  if (!items.length) return null;
  return (
    <ol className="mt-4 space-y-2 border-t border-line pt-3">
      {items.map((item, index) => (
        <li key={`${item.who}-${index}`} className="text-sm leading-relaxed">
          <span className="font-medium">{item.who}. </span>
          <span className="text-muted">{item.what}</span>
        </li>
      ))}
    </ol>
  );
}

export function BubbleLine({ pct, tone }: { pct: number; tone: "red" | "yellow" | "green" }) {
  const fill = tone === "red" ? "bg-[#680a1d]" : tone === "green" ? "bg-ok" : "bg-brass";
  return (
    <div className="mt-2 flex gap-1" aria-label={`${pct} percent`}>
      {Array.from({ length: 10 }, (_, index) => (
        <span key={index} className={`h-2.5 w-2.5 rounded-full ${index < Math.round(pct / 10) ? fill : "bg-line"}`} />
      ))}
    </div>
  );
}
