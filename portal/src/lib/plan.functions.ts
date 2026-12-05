import { existsSync, readFileSync } from "node:fs";
import { createServerFn } from "@tanstack/react-start";

const MODEL = "grok-4.5";

function apiKey() {
  const fromProcess = process.env.XAI_API_KEY?.trim();
  if (fromProcess) return fromProcess;
  const path = `${process.cwd()}/.env`;
  if (!existsSync(path)) return "";
  for (const line of readFileSync(path, "utf8").split("\n")) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#") || !trimmed.startsWith("XAI_API_KEY=")) continue;
    return trimmed.slice("XAI_API_KEY=".length).trim().replace(/^["']|["']$/g, "");
  }
  return "";
}

export const draftPlan = createServerFn({ method: "POST" })
  .validator((input: { speech: string; facts: string }) => ({
    speech: input.speech.slice(0, 2000),
    facts: input.facts.slice(0, 6000),
  }))
  .handler(async ({ data }) => {
    const apiKeyValue = apiKey();
    if (!apiKeyValue) return { ok: false as const, error: "The planner is not available right now." };

    const res = await fetch("https://api.x.ai/v1/chat/completions", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${apiKeyValue}`,
      },
      body: JSON.stringify({
        model: MODEL,
        max_tokens: 700,
        temperature: 0.2,
        messages: [
          {
            role: "system",
            content:
              "You help a bridge working engineer draft a weekly plan for a manager. Use only the facts given. Do not invent dollar totals or quantities. You may lay the jobs across a working week, Monday first for the most serious job, and say which job should wait. Write short sentences a non-specialist can read aloud. No codes, no acronyms. Say street and town, not file numbers. Return JSON only: {\"heard\": string, \"steps\": string[], \"conflict\": string, \"ask\": string}. Each step should start with a weekday.",
          },
          {
            role: "user",
            content: `What the engineer said:\n${data.speech || "(nothing yet)"}\n\nFacts:\n${data.facts}`,
          },
        ],
      }),
    });

    if (!res.ok) return { ok: false as const, error: "The planner did not answer." };
    const body = (await res.json()) as { choices?: { message?: { content?: string } }[] };
    const text = body.choices?.[0]?.message?.content?.trim() ?? "";
    if (!text) return { ok: false as const, error: "The planner returned an empty draft." };
    return { ok: true as const, text };
  });

export function readPlan(text: string) {
  const cleaned = text.replace(/^```json\s*|\s*```$/g, "").trim();
  try {
    const parsed = JSON.parse(cleaned) as {
      heard?: string;
      steps?: string[];
      conflict?: string;
      ask?: string;
    };
    const steps = Array.isArray(parsed.steps) ? parsed.steps.filter(Boolean) : [];
    return {
      heard: parsed.heard ?? "",
      steps,
      conflict: parsed.conflict ?? "",
      ask: parsed.ask ?? "",
    };
  } catch {
    return { heard: "", steps: [text], conflict: "", ask: "" };
  }
}
