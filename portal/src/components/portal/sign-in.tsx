import { useState } from "react";
import { people, type Role } from "@/data/cases";
import { usePortal } from "@/lib/portal-store";

export function SignIn() {
  const signIn = usePortal((state) => state.signIn);
  const startOver = usePortal((state) => state.startOver);
  const [role, setRole] = useState<Role>("manager");
  const [email, setEmail] = useState(people[2].email);
  const [password, setPassword] = useState("demo");

  function choose(next: Role) {
    const person = people.find((item) => item.role === next);
    setRole(next);
    if (person) setEmail(person.email);
  }

  return (
    <main className="min-h-screen bg-paper text-ink">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-10 lg:grid-cols-2 lg:items-center lg:px-8 lg:py-16">
        <section className="min-w-0">
          <p className="text-sm font-medium text-brass">Presentation sign-in</p>
          <h1 className="mt-3 font-serif text-4xl text-navy sm:text-5xl">BridgeOps</h1>
          <p className="mt-4 max-w-md text-lg leading-relaxed">
            One bridge case moves through three desks. Sign in as the person you want to present.
          </p>
          <ol className="mt-8 space-y-3 text-sm leading-relaxed text-muted">
            <li>1. The inspector checks the report and passes it on.</li>
            <li>2. The working engineer builds a plan. They can say it out loud.</li>
            <li>3. The manager sees the ask, the cost, and the crew, then approves, denies, or sets a limit.</li>
          </ol>
        </section>

        <form
          className="min-w-0 rounded-card border border-line bg-card p-5 shadow-sm sm:p-6"
          onSubmit={(event) => {
            event.preventDefault();
            signIn(role);
          }}
        >
          <h2 className="font-serif text-2xl text-navy">Who is at the desk?</h2>
          <div className="mt-4 grid gap-2">
            {people.map((person) => {
              const selected = person.role === role;
              return (
                <button
                  key={person.role}
                  type="button"
                  onClick={() => choose(person.role)}
                  className={`rounded-xl border px-3 py-3 text-left ${
                    selected ? "border-navy bg-navy text-on-navy" : "border-line bg-paper text-ink"
                  }`}
                >
                  <span className="block text-sm font-semibold">{person.name}</span>
                  <span className={`mt-0.5 block text-sm ${selected ? "text-on-navy" : "text-muted"}`}>
                    {person.title}. {person.line}
                  </span>
                </button>
              );
            })}
          </div>

          <label className="mt-5 block text-sm font-medium" htmlFor="email">
            Email
          </label>
          <input
            id="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-3 text-sm"
            autoComplete="username"
          />
          <label className="mt-3 block text-sm font-medium" htmlFor="password">
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="mt-1 w-full rounded-lg border border-line bg-paper px-3 py-3 text-sm"
            autoComplete="current-password"
          />
          <button type="submit" className="mt-5 h-12 w-full rounded-lg bg-brass px-4 text-sm font-semibold text-on-brass">
            Enter this desk
          </button>
          <button type="button" onClick={startOver} className="mt-3 h-11 w-full text-sm text-muted">
            Start the presentation over
          </button>
          <p className="mt-2 text-center text-xs leading-relaxed text-muted">
            Showcase only. Any password works. These are not real agency accounts.
          </p>
        </form>
      </div>
    </main>
  );
}
