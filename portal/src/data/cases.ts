export type Role = "inspector" | "engineer" | "manager" | "contractor";

export type Urgency = "soon" | "later" | "watch";

export type Stage =
  | "with_inspector"
  | "with_engineer"
  | "with_manager"
  | "needs_changes"
  | "approved"
  | "sent_back"
  | "watching";

export interface Person {
  role: Role;
  name: string;
  title: string;
  email: string;
  line: string;
}

export const people: Person[] = [
  {
    role: "inspector",
    name: "Elena Varga",
    title: "Inspection engineer",
    email: "elena.varga@bridgeops.demo",
    line: "Checks what a report actually says before anyone plans work.",
  },
  {
    role: "engineer",
    name: "James Okonkwo",
    title: "Working engineer",
    email: "james.okonkwo@bridgeops.demo",
    line: "Turns a checked finding into a plan, a crew, and a cost.",
  },
  {
    role: "manager",
    name: "Ruth Adler",
    title: "Manager",
    email: "ruth.adler@bridgeops.demo",
    line: "Decides whether the office spends the money.",
  },
  {
    role: "contractor",
    name: "Harborline Construction",
    title: "Outside contractor",
    email: "dispatch@harborline.demo",
    line: "Sees only the jobs this office has approved and shared.",
  },
];

export interface MoneyLine {
  what: string;
  price: string;
  missing: string;
}

export interface ReportLine {
  heading: string;
  body: string;
  marked: string;
}

export interface CaseFile {
  id: string;
  place: string;
  street: string;
  file: string;
  lat: number;
  lon: number;
  headline: string;
  ask: string;
  why: string;
  crew: string;
  when: string;
  report: ReportLine;
  rule?: string;
  money: MoneyLine[];
  source: string;
}

export const caseFiles: CaseFile[] = [
  {
    id: "footing-washout",
    place: "Becket",
    street: "High Street",
    file: "B-03-052",
    lat: 42.332,
    lon: -73.085,
    headline: "The ground under a bridge support is washing away. The report called it a small problem.",
    ask: "Treat this as serious and send one Berkshires crew to place stone before high water.",
    why: "The April 2023 report measured 316 feet of undermining at the abutment footing and marked it minor, to be scheduled later. The inspection handbook lists undermining as a severe example. Minor is a different example: light scour only.",
    crew: "Berkshires contractor. Not the Boston crew.",
    when: "Before spring high water. No work order is open yet.",
    report: {
      heading: "Routine inspection · April 5, 2023",
      body: "Channel, at the footing. Undermining along the abutment.",
      marked: "316 feet · written as minor · schedule later",
    },
    rule: "Handbook section 4.6.4 lists “considerable scouring or undermining” as severe. “Minor scouring” is the small example. They are not the same thing.",
    money: [
      {
        what: "Bridge stone (riprap)",
        price: "$85 a ton",
        missing: "The report measured feet, not tons. There is no dollar total until someone measures the stone.",
      },
    ],
    source: "2026 Bernardston bid, item 983.12",
  },
  {
    id: "two-inspections-disagree",
    place: "Boston",
    street: "Bellevue Street",
    file: "B-16-117",
    lat: 42.349,
    lon: -71.134,
    headline: "Two inspections disagree on how bad the supports are.",
    ask: "Do not buy a repair yet. Send someone back to look, and correct the official record before any money moves.",
    why: "On December 3, 2023 a special inspection rated the supports Poor. The routine inspection seven weeks earlier, and the official record, still say Satisfactory.",
    crew: "An inspector, not a repair crew.",
    when: "Before the next official submission.",
    report: {
      heading: "Special inspection · December 3, 2023",
      body: "Supports under Bellevue Street.",
      marked: "Rated Poor here · official record still says Satisfactory",
    },
    rule: "A two-step gap between a special inspection and the record on file is a conflict, not a work order.",
    money: [
      {
        what: "Repair",
        price: "No price yet",
        missing: "Spending before the two ratings are reconciled would be a guess.",
      },
    ],
    source: "Special inspection, routine inspection, and the official rating",
  },
  {
    id: "winter-shoring",
    place: "Boston",
    street: "Canterbury Street",
    file: "B-16-107",
    lat: 42.291,
    lon: -71.092,
    headline: "Emergency shoring was ordered, then parked until winter.",
    ask: "Put the shoring back on the active list, or write down why waiting through winter is safe. Use a crew that actually does shoring.",
    why: "Work order opened September 18, 2026 for emergency shoring and a temporary repair. Status is deferred for winter. The crew on it does ordinary bridge maintenance, not emergency shoring.",
    crew: "A shoring contractor in Boston. The maintenance crew assigned today is the wrong trade.",
    when: "This was opened as emergency work.",
    report: {
      heading: "Work order · September 18, 2026",
      body: "Emergency shoring and a temporary repair.",
      marked: "Deferred for winter · maintenance crew assigned",
    },
    money: [
      {
        what: "Fast-setting concrete repair",
        price: "$5,000 a cubic yard",
        missing: "The order does not say how many yards. There is no dollar total yet.",
      },
    ],
    source: "2026 Deerfield bid, item 909.5",
  },
  {
    id: "after-the-flood",
    place: "Ashfield",
    street: "State Route 112",
    file: "A-13-001",
    lat: 42.526,
    lon: -72.788,
    headline: "After the July flood, the inspector already wrote this clearly.",
    ask: "Confirm the write-up and pass it on. The flood damage is described. The missing piece is a work order.",
    why: "The August 7, 2026 special inspection says the July 29 flood undermined the west support by up to 2 feet and washed the stone downstream. It is marked critical and immediate. No matching work order was opened in the next six months.",
    crew: "Berkshires contractor, after you sign off.",
    when: "Written as immediate.",
    report: {
      heading: "Special inspection after the flood · August 7, 2026",
      body: "West support. Undermining up to 2 feet. Stone washed downstream.",
      marked: "18 feet · critical · immediate",
    },
    money: [
      {
        what: "Bridge stone (riprap)",
        price: "$85 a ton",
        missing: "18 feet of damage is not a tonnage. Cost stays open.",
      },
    ],
    source: "2026 Bernardston bid, item 983.12",
  },
  {
    id: "route-43-washout",
    place: "Hancock",
    street: "Route 43",
    file: "H-05-010",
    lat: 42.566,
    lon: -73.323,
    headline: "Another footing is undermined, and that report also called it minor.",
    ask: "Place stone at the Route 43 footing after a site measure. One mobilization.",
    why: "The February 2024 report says undermining at the abutment footing and marks it minor. The handbook treats undermining as severe. For this presentation, Elena already corrected it and Ruth already released the job.",
    crew: "Berkshires contractor.",
    when: "Released to the contractor.",
    report: {
      heading: "Routine inspection · February 13, 2024",
      body: "Channel, at the footing. Undermining.",
      marked: "Written as minor · corrected to serious before release",
    },
    rule: "Same handbook line as High Street in Becket.",
    money: [
      {
        what: "Bridge stone (riprap)",
        price: "$85 a ton",
        missing: "Bill tons only after the engineer measures them on site.",
      },
    ],
    source: "2026 Bernardston bid, item 983.12",
  },
];

export interface Trail {
  who: string;
  what: string;
}

export interface LiveCase {
  stage: Stage;
  urgency: Urgency;
  note: string;
  plan: string;
  limit: string;
  statusNote: string;
  trail: Trail[];
}

export const opening: Record<string, LiveCase> = {
  "footing-washout": {
    stage: "with_manager",
    urgency: "soon",
    note: "I agree this is not minor. The footing is undermined.",
    plan: "One Berkshires crew. Place stone at the High Street footing. Do not fold this into the Boston week.",
    limit: "",
    statusNote: "",
    trail: [
      { who: "Elena Varga", what: "Corrected the report from minor to serious and passed it on." },
      { who: "James Okonkwo", what: "Sent you a plan. Have a look." },
    ],
  },
  "two-inspections-disagree": {
    stage: "watching",
    urgency: "soon",
    note: "The special inspection and the official record do not match.",
    plan: "",
    limit: "",
    statusNote: "",
    trail: [{ who: "Elena Varga", what: "Passed this on. She did not call it a repair." }],
  },
  "winter-shoring": {
    stage: "watching",
    urgency: "soon",
    note: "",
    plan: "",
    limit: "",
    statusNote: "Held for winter. Not safe to leave it there without a written reason.",
    trail: [{ who: "The work-order record", what: "Emergency shoring is sitting in winter deferral." }],
  },
  "after-the-flood": {
    stage: "with_engineer",
    urgency: "soon",
    note: "The July flood undermined the west support by up to 2 feet and washed the stone downstream. It is marked critical and immediate. No work order was opened. Please plan one Berkshires crew.",
    plan: "",
    limit: "",
    statusNote: "",
    trail: [{ who: "Elena Varga", what: "Passed the Ashfield flood inspection to the working engineer." }],
  },
  "route-43-washout": {
    stage: "approved",
    urgency: "later",
    note: "Corrected to serious.",
    plan: "One visit. Measure the stone, then place it.",
    limit: "",
    statusNote: "Work in progress. Measuring stone on site before it is placed.",
    trail: [
      { who: "Elena Varga", what: "Corrected minor to serious." },
      { who: "Ruth Adler", what: "Approved the work." },
    ],
  },
};

export function stageLabel(stage: Stage) {
  switch (stage) {
    case "with_inspector":
      return "With inspection";
    case "with_engineer":
      return "With the working engineer";
    case "with_manager":
      return "Waiting on a decision";
    case "needs_changes":
      return "Returned with a condition";
    case "approved":
      return "Approved, work in progress";
    case "sent_back":
      return "Denied";
    case "watching":
      return "Watching";
  }
}

export function progressFor(id: string, stage: Stage) {
  if (id === "winter-shoring" && stage !== "approved") return { pct: 20, tone: "red" as const };
  if (stage === "approved") return { pct: 100, tone: "green" as const };
  if (stage === "sent_back" || stage === "needs_changes") return { pct: 30, tone: "red" as const };
  if (stage === "with_manager") return { pct: 70, tone: "yellow" as const };
  if (stage === "with_engineer") return { pct: 45, tone: "yellow" as const };
  return { pct: 15, tone: "yellow" as const };
}

export function findCase(id: string) {
  const file = caseFiles.find((item) => item.id === id);
  if (!file) throw new Error(id);
  return file;
}

const WEEK_ORDER = ["footing-washout", "winter-shoring", "two-inspections-disagree", "after-the-flood", "route-43-washout"];
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"];

function weekLine(id: string, ask: string) {
  if (id === "footing-washout") {
    return "Critical, and immediate. The April 2023 report measured 316 feet of undermining at the High Street footing and called it minor. The handbook treats undermining as severe. Delegate this to one Berkshires crew to place stone before high water. Do not send the Boston crew.";
  }
  if (id === "winter-shoring") {
    return "Emergency shoring on Canterbury Street was opened, then parked for winter, and the crew on it does maintenance, not shoring. Delegate it to a Boston shoring contractor, or write why waiting is safe. Do not leave the wrong trade on it.";
  }
  if (id === "two-inspections-disagree") {
    return "Bellevue Street is not a repair yet. A special inspection rated the supports Poor. The routine report and the official record still say Satisfactory. Delegate a return visit to an inspector. Do not hire a repair crew until those two ratings agree.";
  }
  if (id === "after-the-flood") {
    return "Ashfield already has a clear post-flood inspection: the July flood undermined the west support and washed stone downstream, marked critical and immediate, with no work order after it. Pass it on. A Berkshires crew can follow the more urgent jobs.";
  }
  if (id === "route-43-washout") {
    return "Hancock was corrected and already released. One visit to measure the stone, then place it. If the Berkshires crew is on Becket, delegate Hancock to the next open day rather than stacking both footings on Monday.";
  }
  return ask;
}

export function plainPlan(ids: string[], speech: string) {
  const chosen = ids
    .map(findCase)
    .sort((a, b) => WEEK_ORDER.indexOf(a.id) - WEEK_ORDER.indexOf(b.id));
  const days = chosen.map((item, index) => {
    const day = WEEKDAYS[index] ?? "The following week";
    return `${day} — ${item.place}, ${item.street}.\n${weekLine(item.id, item.ask)}\nOn site that day: confirm what the report already says, then do only that. ${item.when} ${item.money[0] ? item.money[0].what + " on file is " + item.money[0].price + ". " + item.money[0].missing : ""}`;
  });
  const places = new Set(chosen.map((item) => (item.place === "Boston" ? "Boston" : "Berkshires")));
  const delegation =
    places.size > 1
      ? "Delegation. We may need to split this. One crew cannot cover Boston and the Berkshires in the same week. Give the western jobs to the Berkshires crew and the Boston jobs to a Boston crew, on different days. Do not share a mobilization."
      : "Delegation. One crew can hold this stretch. If that crew is already booked, delegate the later day instead of stacking every job on Monday.";
  const first = chosen[0];
  const order =
    chosen.length > 1
      ? `Order. ${first.place} is first because it cannot wait. ${chosen
          .slice(1)
          .map((item) => `${item.place} follows, not beside it.`)
          .join(" ")}`
      : "Order. This is the only job in the well, so the week belongs to it.";
  const heard = speech.trim() ? `You added: “${speech.trim()}”` : "";
  return [heard, "This week", ...days, order, delegation, "Nothing here is a dollar total. Prices on file are per ton or per cubic yard, and the reports did not give those quantities."]
    .filter(Boolean)
    .join("\n\n");
}
