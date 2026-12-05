import { useEffect, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { Portal } from "@/components/portal/portal";
import { SignIn } from "@/components/portal/sign-in";
import { usePortal } from "@/lib/portal-store";

export const Route = createFileRoute("/")({ component: Home });

function Home() {
  const person = usePortal((state) => state.person);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (usePortal.persist.hasHydrated()) setReady(true);
    return usePortal.persist.onFinishHydration(() => setReady(true));
  }, []);

  if (!ready) return <main className="min-h-screen bg-paper" />;
  if (!person) return <SignIn />;
  return <Portal />;
}
