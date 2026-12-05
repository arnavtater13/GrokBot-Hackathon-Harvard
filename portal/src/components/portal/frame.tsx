import { useState, type ReactNode } from "react";
import { people, type Role } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";

const desks: { role: Role; label: string }[] = [
  { role: "manager", label: "Manager" },
  { role: "engineer", label: "Working engineer" },
  { role: "inspector", label: "Inspection engineer" },
];

export function DeskSwitch({ current, onPick }: { current?: Role; onPick: (role: Role) => void }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <button
        type="button"
        aria-label="Switch desk"
        onClick={() => setOpen((value) => !value)}
        className="grid h-10 w-10 place-items-center rounded-full border border-[#1d4e73] text-lg tracking-widest text-brass"
      >
        ···
      </button>
      {open ? (
        <div className="absolute right-0 z-30 mt-2 w-52 rounded-xl border border-[#1d4e73] bg-[#071422] p-2 shadow-2xl">
          <p className="px-2 pb-1 text-[10px] uppercase tracking-[0.18em] text-muted">Preview desks</p>
          {desks.map((desk) => (
            <button
              key={desk.role}
              type="button"
              onClick={() => {
                onPick(desk.role);
                setOpen(false);
              }}
              className={`block h-10 w-full rounded-lg px-2 text-left text-sm ${current === desk.role ? "bg-navy text-on-navy" : "hover:bg-card"}`}
            >
              {desk.label}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}

export function Frame({ children }: { children: ReactNode }) {
  const person = usePortal((state) => state.person);
  const signIn = usePortal((state) => state.signIn);
  const signOut = usePortal((state) => state.signOut);

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-paper text-ink">
      <header className="shrink-0 border-b border-[#1d4e73] bg-[#071422]/90">
        <div className="flex items-center justify-between gap-3 px-4 py-2.5">
          <div className="min-w-0">
            <p className="text-[10px] tracking-[0.28em] text-brass">MASSDOT</p>
            <p className="font-serif text-2xl uppercase leading-none">Bridge operations</p>
          </div>
          <p className="hidden truncate text-sm text-muted sm:block">{person ? `${person.name} · ${person.title}` : ""}</p>
          <div className="flex items-center gap-2">
            <DeskSwitch current={person?.role} onPick={signIn} />
            <button type="button" onClick={signOut} className="h-10 rounded-lg border border-[#1d4e73] px-3 text-sm">
              Sign out
            </button>
          </div>
        </div>
      </header>
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">{children}</div>
    </div>
  );
}

export function peopleByRole(role: Role) {
  return people.find((item) => item.role === role);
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
    <ol className="mt-3 space-y-2 border-t border-[#1d4e73] pt-3">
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
  const fill = tone === "red" ? "bg-[#ff5d73]" : tone === "green" ? "bg-[#3dde8b]" : "bg-brass";
  return (
    <div className="mt-2 flex gap-1" aria-label={`${pct} percent`}>
      {Array.from({ length: 10 }, (_, index) => (
        <span key={index} className={`h-2 w-2 rounded-full ${index < Math.round(pct / 10) ? fill : "bg-[#1d4e73]"}`} />
      ))}
    </div>
  );
}

export function meterColor(value: number) {
  if (value >= 7) return "text-[#ff8b9a]";
  if (value >= 4) return "text-brass";
  return "text-[#8fd0a8]";
}
