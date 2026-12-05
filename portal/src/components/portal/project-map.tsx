import { useEffect, useState } from "react";
import { jobById, jobs, storyNumber, type BridgeJob } from "@/data/bridges";

const COAST: [number, number][] = [
  [-73.5, 42.08],
  [-73.26, 42.75],
  [-72.55, 42.75],
  [-71.79, 42.7],
  [-71.09, 42.87],
  [-70.6, 42.88],
  [-70.58, 42.62],
  [-70.78, 42.58],
  [-70.92, 42.36],
  [-70.72, 42.2],
  [-70.48, 41.93],
  [-70.3, 41.78],
  [-70.02, 41.68],
  [-69.96, 41.55],
  [-70.25, 41.62],
  [-70.55, 41.74],
  [-70.95, 41.52],
  [-71.35, 41.58],
  [-71.95, 41.73],
  [-72.55, 41.78],
  [-73.05, 42.03],
  [-73.5, 42.08],
];

const BOX = { minLon: -73.55, maxLon: -69.9, minLat: 41.22, maxLat: 42.92, w: 1000, h: 640 };

function xy(lon: number, lat: number) {
  return {
    x: ((lon - BOX.minLon) / (BOX.maxLon - BOX.minLon)) * BOX.w,
    y: ((BOX.maxLat - lat) / (BOX.maxLat - BOX.minLat)) * BOX.h,
  };
}

function pathFrom(points: [number, number][]) {
  return points
    .map((point, index) => {
      const spot = xy(point[0], point[1]);
      return `${index === 0 ? "M" : "L"}${spot.x.toFixed(1)} ${spot.y.toFixed(1)}`;
    })
    .join(" ");
}

const coast = pathFrom(COAST);
const pike = pathFrom([
  [-73.45, 42.16],
  [-72.6, 42.2],
  [-71.8, 42.28],
  [-71.1, 42.35],
]);

export function ProjectMap({
  selectedId,
  onSelect,
  compact = false,
  backdrop = false,
}: {
  selectedId?: string;
  onSelect?: (id: string) => void;
  compact?: boolean;
  backdrop?: boolean;
}) {
  const selected = selectedId ? jobById(selectedId) : null;
  const [box, setBox] = useState({ x: 0, y: 0, w: BOX.w, h: BOX.h });

  useEffect(() => {
    if (!selected || backdrop) {
      setBox({ x: 0, y: 0, w: BOX.w, h: BOX.h });
      return;
    }
    const spot = xy(selected.lon, selected.lat);
    const w = compact ? 460 : 340;
    const h = w * (BOX.h / BOX.w);
    setBox({
      x: Math.max(0, Math.min(BOX.w - w, spot.x - w / 2)),
      y: Math.max(0, Math.min(BOX.h - h, spot.y - h / 2)),
      w,
      h,
    });
  }, [selected, compact, backdrop]);

  function zoom(dir: number) {
    if (backdrop) return;
    setBox((current) => {
      const nextW = Math.min(BOX.w, Math.max(180, current.w * (dir > 0 ? 0.72 : 1.28)));
      const nextH = nextW * (BOX.h / BOX.w);
      const cx = current.x + current.w / 2;
      const cy = current.y + current.h / 2;
      return {
        x: Math.max(0, Math.min(BOX.w - nextW, cx - nextW / 2)),
        y: Math.max(0, Math.min(BOX.h - nextH, cy - nextH / 2)),
        w: nextW,
        h: nextH,
      };
    });
  }

  return (
    <div className={`relative overflow-hidden ${backdrop ? "h-full w-full" : "rounded-2xl border border-[#1d4e73] bg-[#041018]"}`}>
      <svg
        viewBox={`${box.x} ${box.y} ${box.w} ${box.h}`}
        className={backdrop ? "h-full w-full" : compact ? "h-44 w-full" : "h-full min-h-72 w-full"}
        role="img"
        aria-label="Massachusetts bridges on file"
      >
        <defs>
          <radialGradient id="bay" cx="70%" cy="55%" r="55%">
            <stop offset="0%" stopColor="#1a6cb5" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#041018" stopOpacity="0" />
          </radialGradient>
          <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
            <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#14558f" strokeOpacity="0.25" strokeWidth="1" />
          </pattern>
        </defs>
        <rect x="0" y="0" width={BOX.w} height={BOX.h} fill="#071422" />
        <rect x="0" y="0" width={BOX.w} height={BOX.h} fill="url(#grid)" />
        <rect x="0" y="0" width={BOX.w} height={BOX.h} fill="url(#bay)" />
        <path d={coast} fill="#0c2c46" stroke="#3ec2ff" strokeWidth="2.5" pointerEvents="none" />
        <path d={pike} fill="none" stroke="#f9cf51" strokeOpacity="0.28" strokeWidth="2" pointerEvents="none" />
        {jobs.map((item) => (
          <Pin key={item.bdept} item={item} active={item.id === selected?.id} onSelect={backdrop ? undefined : onSelect} />
        ))}
      </svg>
      {backdrop ? null : (
        <>
          <div className="absolute right-3 top-3 flex flex-col gap-2">
            <button type="button" onClick={() => zoom(1)} className="h-8 w-8 rounded-md border border-[#1d4e73] bg-[#071422]/80 text-lg text-ink">
              +
            </button>
            <button type="button" onClick={() => zoom(-1)} className="h-8 w-8 rounded-md border border-[#1d4e73] bg-[#071422]/80 text-lg text-ink">
              −
            </button>
          </div>
          <p className="pointer-events-none absolute bottom-2 left-3 text-[10px] uppercase tracking-[0.22em] text-[#9fd4ff]">
            {jobs.length} bridges on the Massachusetts file
          </p>
        </>
      )}
    </div>
  );
}

function Pin({ item, active, onSelect }: { item: BridgeJob; active: boolean; onSelect?: (id: string) => void }) {
  const spot = xy(item.lon, item.lat);
  const number = storyNumber(item.id);
  const hot = item.rating <= 3;
  return (
    <g
      onClick={onSelect ? () => onSelect(item.id) : undefined}
      className={onSelect ? "cursor-pointer" : ""}
      pointerEvents={onSelect ? "auto" : "none"}
    >
      <circle
        cx={spot.x}
        cy={spot.y}
        r={active ? 16 : number ? 9 : 4.5}
        fill={active ? "#f9cf51" : hot ? "#ff5d73" : "#3ec2ff"}
        stroke={active ? "#fff8df" : "#071422"}
        strokeWidth={active ? 2 : 1}
      />
      {number ? (
        <text
          x={spot.x}
          y={spot.y + 4}
          textAnchor="middle"
          fontSize="11"
          fill={active ? "#1c1604" : "#f4f7fb"}
          fontFamily="Barlow Condensed, sans-serif"
          pointerEvents="none"
        >
          {number}
        </text>
      ) : null}
      {active ? (
        <text x={spot.x + 20} y={spot.y + 4} fontSize="15" fill="#f4f7fb" fontFamily="Barlow Condensed, sans-serif" pointerEvents="none">
          {item.place}
        </text>
      ) : null}
    </g>
  );
}
