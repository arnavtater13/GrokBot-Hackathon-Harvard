import { create } from "zustand";
import { persist } from "zustand/middleware";
import { opening, people, type LiveCase, type Person, type Role, type Urgency } from "@/data/cases";

interface PortalState {
  person: Person | null;
  live: Record<string, LiveCase>;
  signIn: (role: Role) => void;
  signOut: () => void;
  startOver: () => void;
  setUrgency: (id: string, urgency: Urgency) => void;
  setNote: (id: string, note: string) => void;
  setStatusNote: (id: string, statusNote: string) => void;
  passToEngineer: (id: string) => void;
  savePlan: (id: string, plan: string) => void;
  passToManager: (ids: string[]) => void;
  decide: (id: string, kind: "approve" | "deny" | "condition", text: string) => void;
}

function cloneOpening() {
  return structuredClone(opening);
}

let choseDesk = false;

export const usePortal = create<PortalState>()(
  persist(
    (set, get) => ({
      person: null,
      live: cloneOpening(),
      signIn: (role) => {
        choseDesk = true;
        const person = people.find((item) => item.role === role) ?? null;
        set({ person });
      },
      signOut: () => {
        choseDesk = true;
        set({ person: null });
      },
      startOver: () => set({ person: null, live: cloneOpening() }),
      setUrgency: (id, urgency) => {
        const current = get().live[id];
        if (!current) return;
        set({ live: { ...get().live, [id]: { ...current, urgency } } });
      },
      setNote: (id, note) => {
        const current = get().live[id];
        if (!current) return;
        set({ live: { ...get().live, [id]: { ...current, note } } });
      },
      setStatusNote: (id, statusNote) => {
        const current = get().live[id];
        if (!current) return;
        set({ live: { ...get().live, [id]: { ...current, statusNote } } });
      },
      passToEngineer: (id) => {
        const current = get().live[id];
        if (!current) return;
        const note = current.note.trim();
        const trail = [...current.trail];
        if (note && !trail.some((item) => item.what === note)) {
          trail.push({ who: "Elena Varga", what: note });
        }
        trail.push({ who: "Elena Varga", what: "Passed this to the working engineer." });
        set({
          live: {
            ...get().live,
            [id]: {
              ...current,
              stage: "with_engineer",
              trail,
            },
          },
        });
      },
      savePlan: (id, plan) => {
        const current = get().live[id];
        if (!current) return;
        set({ live: { ...get().live, [id]: { ...current, plan } } });
      },
      passToManager: (ids) => {
        const live = { ...get().live };
        for (const id of ids) {
          const current = live[id];
          if (!current) continue;
          live[id] = {
            ...current,
            stage: "with_manager",
            trail: [...current.trail, { who: "James Okonkwo", what: "Sent you a plan. Have a look." }],
          };
        }
        set({ live });
      },
      decide: (id, kind, text) => {
        const current = get().live[id];
        if (!current) return;
        if (kind === "approve") {
          set({
            live: {
              ...get().live,
              [id]: {
                ...current,
                stage: "approved",
                limit: "",
                trail: [...current.trail, { who: "Ruth Adler", what: "Approved the plan and the resources asked for." }],
              },
            },
          });
          return;
        }
        if (kind === "deny") {
          set({
            live: {
              ...get().live,
              [id]: {
                ...current,
                stage: "sent_back",
                note: text || current.note,
                trail: [
                  ...current.trail,
                  { who: "Ruth Adler", what: text ? `Sent it back. ${text}` : "Sent it back." },
                ],
              },
            },
          });
          return;
        }
        set({
          live: {
            ...get().live,
            [id]: {
              ...current,
              stage: "needs_changes",
              limit: text,
              trail: [
                ...current.trail,
                {
                  who: "Ruth Adler",
                  what: text ? `Approved only with this limit: ${text}` : "Approved only with a limit.",
                },
              ],
            },
          },
        });
      },
    }),
    { name: "bridgeops-desks", version: 1, merge: (persisted, current) => {
      const saved = (persisted ?? {}) as Partial<PortalState>;
      const savedLive = saved.live ?? {};
      const live = { ...current.live };
      for (const [id, item] of Object.entries(savedLive)) {
        const base = current.live[id];
        if (!base) {
          live[id] = item;
          continue;
        }
        if (base.stage === "with_engineer") {
          live[id] = { ...base };
          continue;
        }
        live[id] = { ...item, plan: base.plan };
      }
      return {
        ...current,
        ...saved,
        live,
        person: choseDesk ? current.person : (saved.person ?? null),
      };
    } },
  ),
);
