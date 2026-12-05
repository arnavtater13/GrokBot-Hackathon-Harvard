import { useEffect, useState } from "react";
import { findCase } from "@/data/cases";

export function useQuickLook() {
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      const typing = target?.tagName === "INPUT" || target?.tagName === "TEXTAREA";
      if (event.code === "Space" && hoverId && !typing) {
        event.preventDefault();
        setOpenId(hoverId);
      }
      if (event.key === "Escape") setOpenId(null);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [hoverId]);

  return { hoverId, setHoverId, openId, setOpenId };
}

export function ReportPreview({ id, onClose }: { id: string | null; onClose: () => void }) {
  if (!id) return null;
  const file = findCase(id);
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-6" onClick={onClose}>
      <article className="max-h-[80vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[#1d4e73] bg-[#102536] p-6 shadow-2xl" onClick={(event) => event.stopPropagation()}>
        <p className="text-xs uppercase tracking-[0.16em] text-brass">
          {file.place} · {file.street}
        </p>
        <h2 className="mt-2 font-serif text-3xl uppercase leading-none">{file.headline}</h2>
        <p className="mt-4 text-sm text-muted">{file.report.heading}</p>
        <p className="mt-2 text-sm leading-relaxed">{file.report.body}</p>
        <p className="mt-3 text-sm text-urgent">{file.report.marked}</p>
        {file.rule ? <p className="mt-3 text-sm leading-relaxed text-muted">{file.rule}</p> : null}
        <p className="mt-4 text-xs text-muted">Press Esc or click away to close.</p>
      </article>
    </div>
  );
}

export function HoverNote({ id }: { id: string }) {
  const file = findCase(id);
  return (
    <div className="pointer-events-none absolute right-0 z-30 mt-1 w-64 rounded-xl border border-[#1d4e73] bg-[#071422] p-3 text-left shadow-xl">
      <p className="text-xs text-brass">{file.report.heading}</p>
      <p className="mt-1 text-xs leading-relaxed">{file.report.body}</p>
      <p className="mt-2 text-[10px] uppercase tracking-wide text-muted">Space for the full page</p>
    </div>
  );
}
