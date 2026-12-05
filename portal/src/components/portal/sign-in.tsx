import { useState } from "react";
import { people, type Role } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";

const desks: { role: Role; label: string }[] = [
  { role: "manager", label: "Manager" },
  { role: "engineer", label: "Working engineer" },
  { role: "inspector", label: "Inspection engineer" },
];

export function SignIn() {
  const signIn = usePortal((state) => state.signIn);
  const [role, setRole] = useState<Role>("manager");
  const person = people.find((item) => item.role === role) ?? people[2];
  const [username, setUsername] = useState(person.email.split("@")[0]);
  const [password, setPassword] = useState("");

  function choose(next: Role) {
    const match = people.find((item) => item.role === next);
    setRole(next);
    if (match) setUsername(match.email.split("@")[0]);
  }

  return (
    <main className="grid min-h-screen bg-paper lg:grid-cols-2">
      <section className="relative min-h-[42vh] overflow-hidden">
        <img src="/bridge-night.jpg" alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#071422] via-[#071422]/20 to-[#14558f]/25" />
        <div className="relative flex h-full flex-col justify-between p-6 sm:p-10">
          <p className="text-xs font-medium tracking-[0.28em] text-brass">MASSDOT</p>
          <div>
            <p className="font-serif text-5xl uppercase leading-none text-white sm:text-7xl">Bridge operations</p>
            <p className="mt-3 max-w-md text-sm text-white/80">Highway division · structures</p>
          </div>
        </div>
      </section>

      <form
        className="flex items-center px-6 py-10 sm:px-12"
        onSubmit={(event) => {
          event.preventDefault();
          signIn(role);
        }}
      >
        <div className="w-full max-w-md">
          <p className="text-xs tracking-[0.22em] text-brass">EMPLOYEE SIGN IN</p>
          <h1 className="mt-2 font-serif text-5xl uppercase text-ink">Welcome back</h1>
          <label className="mt-8 block text-sm" htmlFor="username">
            Username
          </label>
          <input
            id="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            autoComplete="username"
            className="mt-1 w-full rounded-lg border border-line bg-card px-3 py-3 text-sm"
          />
          <label className="mt-4 block text-sm" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            className="mt-1 w-full rounded-lg border border-line bg-card px-3 py-3 text-sm"
          />
          <fieldset className="mt-4">
            <legend className="text-sm">Desk</legend>
            <div className="mt-2 grid gap-2">
              {desks.map((desk) => (
                <button
                  key={desk.role}
                  type="button"
                  onClick={() => choose(desk.role)}
                  className={`h-11 rounded-lg border px-3 text-left text-sm ${
                    role === desk.role ? "border-brass bg-navy text-on-navy" : "border-line bg-card"
                  }`}
                >
                  {desk.label}
                </button>
              ))}
            </div>
          </fieldset>
          <button type="submit" className="mt-6 h-12 w-full rounded-lg bg-brass text-sm font-semibold text-on-brass">
            Sign in
          </button>
        </div>
      </form>
    </main>
  );
}
