import { useState } from "react";
import { jobById, jobs } from "@/data/bridges";

interface SpeechRec {
  lang: string;
  interimResults: boolean;
  start: () => void;
  onresult: (event: { results: ArrayLike<{ 0?: { transcript?: string }; isFinal?: boolean }> }) => void;
  onerror: () => void;
  onend: () => void;
}

export function Well({
  heard,
  onHeard,
  onFile,
  onProject,
}: {
  heard?: string;
  onHeard?: (text: string) => void;
  onFile?: (name: string) => void;
  onProject?: (id: string) => void;
}) {
  const [listening, setListening] = useState(false);
  const [over, setOver] = useState(false);
  const [missed, setMissed] = useState("");

  async function listen() {
    setMissed("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
    } catch {
      setMissed("Allow the microphone in the browser bar, then press the well again.");
      return;
    }
    const speechWindow = window as Window & {
      SpeechRecognition?: new () => SpeechRec;
      webkitSpeechRecognition?: new () => SpeechRec;
    };
    const Ctor = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!Ctor) {
      setMissed("This browser has no speech recognition.");
      return;
    }
    const rec = new Ctor();
    rec.lang = "en-US";
    rec.interimResults = true;
    rec.onresult = (event) => {
      let said = "";
      for (let index = 0; index < event.results.length; index += 1) {
        said += event.results[index]?.[0]?.transcript ?? "";
      }
      if (said.trim()) onHeard?.(said.trim());
    };
    rec.onerror = () => {
      setListening(false);
      setMissed("The microphone did not come through.");
    };
    rec.onend = () => setListening(false);
    setListening(true);
    rec.start();
  }

  function takeFile(file: File) {
    onFile?.(file.name);
    const upper = file.name.toUpperCase();
    const hit = jobs.find((item) => upper.includes(item.bdept));
    if (hit) onProject?.(hit.id);
  }

  return (
    <div className="flex min-w-0 items-center gap-4">
      <div
        className={`relative h-36 w-36 shrink-0 ${over ? "scale-105" : ""} ${listening ? "well-live" : ""}`}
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
          if (file) takeFile(file);
        }}
      >
        <span className="hole-ring absolute inset-0 rounded-full border border-dashed border-[#3ec2ff]/70" />
        <span className="absolute inset-3 rounded-full bg-[radial-gradient(circle_at_50%_45%,#02060c_0_28%,#123a5c_58%,#f9cf51_74%,transparent_76%)] shadow-[0_0_48px_rgba(62,194,255,0.45)]" />
        <button type="button" onClick={() => void listen()} className="absolute inset-8 z-10 rounded-full text-center">
          <span className="block font-serif text-2xl uppercase tracking-wide text-brass">{listening ? "Live" : "Speak"}</span>
        </button>
      </div>
      <div className="min-w-0">
        <p className="font-serif text-4xl uppercase leading-none tracking-wide text-brass">The well</p>
        <p className="mt-1 max-w-md text-sm text-muted">Speak, or drop a bridge file or a paper. It reads the Massachusetts record.</p>
        <label className="mt-2 inline-flex h-9 cursor-pointer items-center rounded-full border border-[#1d4e73] px-3 text-xs text-[#b7d7ee]">
          Upload a document
          <input
            type="file"
            className="sr-only"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) takeFile(file);
            }}
          />
        </label>
        {heard ? <p className="mt-2 line-clamp-2 text-sm leading-relaxed">{heard}</p> : null}
        {missed ? <p className="mt-1 text-xs text-urgent">{missed}</p> : null}
      </div>
    </div>
  );
}

export function matchSpeech(text: string) {
  const said = text.toLowerCase();
  const byStreet = jobs.find((item) => item.street.length > 4 && said.includes(item.street.toLowerCase()));
  if (byStreet) return byStreet;
  const byFile = jobs.find((item) => said.includes(item.bdept.toLowerCase()));
  if (byFile) return byFile;
  const towns = jobs.filter((item) => said.includes(item.place.toLowerCase()));
  return towns[0] ?? null;
}

export function heardLine(text: string) {
  const hit = matchSpeech(text);
  if (!hit) return `The well heard: ${text}`;
  const job = jobById(hit.id);
  return `The well heard: ${text}. That is ${job.place}, ${job.street}. Rating ${job.rating} on file, ${job.flags} open flags.`;
}
