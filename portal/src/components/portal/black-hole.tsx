import { useState } from "react";

interface SpeechRec {
  lang: string;
  start: () => void;
  onresult: (event: { results: { 0?: { 0?: { transcript?: string } } } }) => void;
  onerror: () => void;
  onend: () => void;
}

export function BlackHole({
  title,
  heard,
  onHeard,
  onFile,
  onProject,
}: {
  title: string;
  heard?: string;
  onHeard?: (text: string) => void;
  onFile?: (name: string) => void;
  onProject?: (id: string) => void;
}) {
  const [listening, setListening] = useState(false);
  const [over, setOver] = useState(false);
  const [missed, setMissed] = useState("");

  function listen() {
    const speechWindow = window as Window & {
      SpeechRecognition?: new () => SpeechRec;
      webkitSpeechRecognition?: new () => SpeechRec;
    };
    const Ctor = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!Ctor) {
      setMissed("This browser has no microphone. Type in the box under the well.");
      return;
    }
    const rec = new Ctor();
    rec.lang = "en-US";
    rec.onresult = (event) => {
      const said = event.results[0]?.[0]?.transcript;
      if (said) onHeard?.(said);
      setListening(false);
    };
    rec.onerror = () => {
      setListening(false);
      setMissed("The microphone did not come through.");
    };
    rec.onend = () => setListening(false);
    setMissed("");
    setListening(true);
    rec.start();
  }

  return (
    <div className="flex items-center gap-4">
      <div
        className={`relative h-32 w-32 shrink-0 ${over ? "scale-105" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={(event) => {
          event.preventDefault();
          setOver(false);
          const id = event.dataTransfer.getData("application/x-project");
          if (id) onProject?.(id);
          const file = event.dataTransfer.files?.[0];
          if (file) onFile?.(file.name);
        }}
      >
        <span className="hole-ring absolute inset-0 rounded-full border border-dashed border-brass/70" />
        <span className="absolute inset-3 rounded-full bg-[radial-gradient(circle_at_center,#02060c_0%,#02060c_42%,#14558f_70%,transparent_72%)] shadow-[0_0_40px_rgba(20,85,143,0.85)]" />
        <button
          type="button"
          onClick={listen}
          className="absolute inset-6 z-10 rounded-full text-xs font-semibold tracking-wide text-brass"
        >
          {listening ? "Listening" : "Speak"}
        </button>
      </div>
      <div className="min-w-0">
        <p className="font-serif text-3xl uppercase tracking-wide text-brass">{title}</p>
        <p className="mt-1 text-sm text-muted">Speak into it, or drop a project or a paper.</p>
        <label className="mt-2 inline-flex h-9 cursor-pointer items-center rounded-full border border-line px-3 text-xs text-muted">
          Upload a document
          <input
            type="file"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) onFile?.(file.name);
            }}
          />
        </label>
        {heard ? <p className="mt-2 text-sm leading-relaxed">{heard}</p> : null}
        {missed ? <p className="mt-1 text-xs text-urgent">{missed}</p> : null}
      </div>
    </div>
  );
}
