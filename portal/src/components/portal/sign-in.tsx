import { useState } from "react";
import { type Role } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";
import { DeskSwitch } from "./frame";
import { ProjectMap } from "./project-map";

export function SignIn() {
  const signIn = usePortal((state) => state.signIn);
  const [role, setRole] = useState<Role>("manager");
  const [badge, setBadge] = useState("");
  const [passcode, setPasscode] = useState("");

  return (
    <main className="relative h-screen overflow-hidden bg-[#041018] text-ink">
      <div className="absolute inset-0">
        <ProjectMap backdrop />
      </div>
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,transparent_0%,#041018_78%)]" />
      <header className="absolute right-4 top-4 z-20 flex items-center gap-3">
        <p className="text-[10px] tracking-[0.28em] text-brass">MASSDOT</p>
        <div className="pointer-events-auto">
          <DeskSwitch current={role} onPick={setRole} />
        </div>
      </header>
      <form
        className="relative z-10 flex h-full items-center justify-center px-4"
        onSubmit={(event) => {
          event.preventDefault();
          signIn(role);
        }}
      >
        <div className="w-full max-w-md rounded-3xl border border-[#3ec2ff]/40 bg-[#071422]/75 p-8 shadow-[0_0_80px_rgba(20,85,143,0.45)] backdrop-blur-md">
          <p className="text-[11px] tracking-[0.32em] text-[#3ec2ff]">STRUCTURES</p>
          <h1 className="mt-2 font-serif text-6xl uppercase leading-none text-white">Open the desk</h1>
          <p className="mt-3 text-sm text-[#b7d7ee]">Massachusetts bridge file. The map behind this is the live set.</p>
          <label className="mt-8 block text-xs uppercase tracking-[0.16em] text-muted" htmlFor="badge">
            Badge
          </label>
          <input
            id="badge"
            value={badge}
            onChange={(event) => setBadge(event.target.value)}
            autoComplete="username"
            className="mt-2 w-full border-b border-[#1d4e73] bg-transparent px-1 py-2 text-lg outline-none focus:border-brass"
          />
          <label className="mt-5 block text-xs uppercase tracking-[0.16em] text-muted" htmlFor="passcode">
            Passcode
          </label>
          <input
            id="passcode"
            type="password"
            value={passcode}
            onChange={(event) => setPasscode(event.target.value)}
            autoComplete="current-password"
            className="mt-2 w-full border-b border-[#1d4e73] bg-transparent px-1 py-2 text-lg outline-none focus:border-brass"
          />
          <button type="submit" className="mt-8 h-12 w-full rounded-full bg-brass text-sm font-semibold uppercase tracking-[0.18em] text-on-brass">
            Enter
          </button>
        </div>
      </form>
    </main>
  );
}
