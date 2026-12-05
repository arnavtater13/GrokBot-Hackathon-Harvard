import type { ReactNode } from "react";
import { usePortal } from "@/lib/portal-store";

export function Frame({ children }: { children: ReactNode }) {
  const person = usePortal((state) => state.person);
  const signOut = usePortal((state) => state.signOut);

  return (
    <div className="min-h-screen overflow-x-hidden bg-paper text-ink">
      <header className="border-b border-line bg-navy text-on-navy">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="min-w-0">
            <p className="font-serif text-xl">BridgeOps</p>
            <p className="truncate text-sm text-on-navy">{person ? `${person.name} · ${person.title}` : ""}</p>
          </div>
          <button
            type="button"
            onClick={signOut}
            className="h-11 shrink-0 rounded-lg border border-on-navy px-3 text-sm text-on-navy"
          >
            Sign out
          </button>
        </div>
      </header>
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">{children}</div>
    </div>
  );
}

export function FileNote({ file }: { file: string }) {
  return <p className="text-xs text-muted">Bridge file {file}, if someone asks for the record.</p>;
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
    <ol className="mt-6 space-y-2 border-t border-line pt-4">
      {items.map((item, index) => (
        <li key={`${item.who}-${index}`} className="text-sm leading-relaxed">
          <span className="font-medium">{item.who}. </span>
          <span className="text-muted">{item.what}</span>
        </li>
      ))}
    </ol>
  );
}
