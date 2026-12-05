import { caseFiles } from "@/data/cases";
import riskRows from "@/data/bridge_risk.json";
import flagRows from "@/data/flags.json";

type RiskRow = {
  bdept: string;
  town: string;
  facility: string;
  district: string;
  open_flags: number;
  lowest_rating: number;
  score: number;
  scour_critical: number | null;
  scour_is_critical: boolean;
};

type FlagRow = {
  bdept: string;
  rank: number;
  summary: string;
  title: string;
  suggested_action: string;
};

const TOWNS: Record<string, [number, number]> = {
  Ashfield: [42.526, -72.788],
  Becket: [42.332, -73.085],
  Boston: [42.347, -71.07],
  Buckland: [42.592, -72.792],
  Cambridge: [42.373, -71.109],
  Cheshire: [42.562, -73.163],
  Clarksburg: [42.717, -73.083],
  Colrain: [42.673, -72.697],
  Conway: [42.51, -72.7],
  Hancock: [42.566, -73.323],
  "New Ashford": [42.608, -73.248],
  "New Marlborough": [42.123, -73.229],
  "North Adams": [42.701, -73.109],
  Pittsfield: [42.45, -73.255],
  Sandisfield: [42.11, -73.144],
  Sheffield: [42.11, -73.355],
  Somerville: [42.387, -71.1],
  Stockbridge: [42.287, -73.321],
  Washington: [42.371, -73.157],
  "West Stockbridge": [42.337, -73.366],
};

const STORY: Record<string, string> = {
  "B-03-052": "footing-washout",
  "B-16-117": "two-inspections-disagree",
  "B-16-107": "winter-shoring",
  "A-13-001": "after-the-flood",
  "H-05-010": "route-43-washout",
};

export interface BridgeJob {
  id: string;
  bdept: string;
  place: string;
  street: string;
  lat: number;
  lon: number;
  headline: string;
  detail: string;
  ask: string;
  crew: string;
  district: string;
  rating: number;
  flags: number;
  score: number;
  risk: number;
  safety: number;
  observations: number;
  severity: number;
  story: boolean;
}

function jitter(id: string, town: string) {
  let hash = 0;
  for (const char of id) hash = (hash * 33 + char.charCodeAt(0)) >>> 0;
  const scale = town === "Boston" || town === "Cambridge" || town === "Somerville" ? 0.055 : 0.028;
  return {
    lat: (((hash % 100) / 100) - 0.5) * scale,
    lon: ((((hash >> 8) % 100) / 100) - 0.5) * scale,
  };
}

function prettyRoad(facility: string) {
  const cut = facility.replace(/\s+/g, " ").replace(/^(HWY|ST|US|I)\s+/i, "").split("/")[0].trim();
  return cut
    .toLowerCase()
    .replace(/\b\w/g, (char) => char.toUpperCase())
    .replace(/\bRd\b/g, "Road")
    .replace(/\bSt\b/g, "Street")
    .replace(/\bAve\b/g, "Avenue")
    .replace(/\bDr\b/g, "Drive")
    .replace(/\bLn\b/g, "Lane");
}

function meters(row: RiskRow) {
  const rating = row.lowest_rating ?? 5;
  const severity = Math.max(1, Math.min(10, 10 - rating));
  const risk = Math.max(1, Math.min(10, Math.round(row.score / 13)));
  const safety = row.scour_is_critical ? 9 : Math.max(1, Math.min(10, 11 - (row.scour_critical ?? 8)));
  const observations = Math.max(1, Math.min(10, row.open_flags || 1));
  return { risk, safety, observations, severity };
}

const topFlag = new Map<string, FlagRow>();
for (const flag of flagRows as FlagRow[]) {
  const current = topFlag.get(flag.bdept);
  if (!current || flag.rank < current.rank) topFlag.set(flag.bdept, flag);
}

export const jobs: BridgeJob[] = (riskRows as RiskRow[]).map((row) => {
  const story = caseFiles.find((item) => item.id === STORY[row.bdept]);
  const base = TOWNS[row.town] ?? [42.35, -72.4];
  const shift = jitter(row.bdept, row.town);
  const flag = topFlag.get(row.bdept);
  const scored = meters(row);
  const district = row.district === "01" ? "Berkshires" : "Boston";
  return {
    id: story?.id ?? row.bdept,
    bdept: row.bdept,
    place: row.town,
    street: story?.street ?? prettyRoad(row.facility),
    lat: story?.lat ?? base[0] + shift.lat,
    lon: story?.lon ?? base[1] + shift.lon,
    headline: story?.headline ?? flag?.summary ?? `${row.town} bridge. Lowest rating on file is ${row.lowest_rating}.`,
    detail: story?.why ?? flag?.title ?? `${row.open_flags} open flags on file.`,
    ask: story?.ask ?? flag?.suggested_action ?? "Look at the open flags before any money moves.",
    crew: story?.crew ?? `${district} crew`,
    district,
    rating: row.lowest_rating,
    flags: row.open_flags,
    score: row.score,
    ...scored,
    story: Boolean(story),
  };
});

export const jobsByScore = [...jobs].sort((a, b) => b.score - a.score);

export function jobById(id: string) {
  return jobs.find((item) => item.id === id || item.bdept === id) ?? jobsByScore[0];
}

export function storyNumber(id: string) {
  const index = caseFiles.findIndex((item) => item.id === id);
  return index >= 0 ? index + 1 : null;
}

export function rateFeature(name: string) {
  const text = name.toLowerCase();
  if (/scour|undermin|footing|wash|collapse/.test(text)) return 8;
  if (/rating|conflict|disagree|flood/.test(text)) return 7;
  if (/crack|rust|steel|joint|deck/.test(text)) return 6;
  if (/paint|graffiti|vegetat|debris/.test(text)) return 3;
  return 5;
}
