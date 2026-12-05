import { useEffect, useState } from "react";
import { caseFiles, type CaseFile } from "@/data/cases";

const COAST: [number, number][] = [
  [-73.5, 42.08],
  [-73.26, 42.75],
  [-72.55, 42.73],
  [-71.9, 42.7],
  [-71.5, 42.75],
  [-71.08, 42.87],
  [-70.8, 42.89],
  [-70.57, 42.81],
  [-70.59, 42.66],
  [-70.67, 42.58],
  [-70.9, 42.46],
  [-70.98, 42.34],
  [-70.86, 42.28],
  [-70.62, 42.16],
  [-70.48, 41.95],
  [-70.28, 41.76],
  [-70.02, 41.66],
  [-69.95, 41.55],
  [-70.2, 41.6],
  [-70.55, 41.73],
  [-70.78, 41.58],
  [-71.1, 41.5],
  [-71.55, 41.55],
  [-72.05, 41.68],
  [-72.7, 41.78],
  [-73.15, 42.02],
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

export function ProjectMap({
  selectedId,
  onSelect,
  compact = false,
}: {
  selectedId: string;
  onSelect: (id: string) => void;
  compact?: boolean;
}) {
  const selected = caseFiles.find((item) => item.id === selectedId) ?? caseFiles[0];
  const [box, setBox] = useState({ x: 0, y: 0, w: BOX.w, h: BOX.h });

  useEffect(() => {
    const spot = xy(selected.lon, selected.lat);
    const w = compact ? 520 : 380;
    const h = w * (BOX.h / BOX.w);
    setBox({
      x: Math.max(0, Math.min(BOX.w - w, spot.x - w / 2)),
      y: Math.max(0, Math.min(BOX.h - h, spot.y - h / 2)),
      w,
      h,
    });
  }, [selected.lat, selected.lon, compact]);

  function zoom(dir: number) {
    setBox((current) => {
      const nextW = Math.min(BOX.w, Math.max(220, current.w * (dir > 0 ? 0.72 : 1.28)));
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

  const coast = pathFrom(COAST);
  const pike = pathFrom([
    [-73.45, 42.16],
    [-72.6, 42.2],
    [-71.8, 42.28],
    [-71.1, 42.35],
  ]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-line bg-[#141a22]">
      <svg
        viewBox={`${box.x} ${box.y} ${box.w} ${box.h}`}
        className={compact ? "h-44 w-full" : "h-[28rem] w-full"}
        role="img"
        aria-label="Massachusetts bridge projects"
      >
        <rect x="0" y="0" width={BOX.w} height={BOX.h} fill="#2a3038" />
        <path d={coast} fill="#8b939c" stroke="#d5d8dc" strokeWidth="3" pointerEvents="none" />
        <path d={pike} fill="none" stroke="#6e767e" strokeOpacity="0.7" strokeWidth="2" pointerEvents="none" />
        <text x={xy(-71.06, 42.36).x} y={xy(-71.06, 42.36).y} fill="#4e565e" fontSize="18" fontFamily="Barlow Condensed, sans-serif" pointerEvents="none">Boston</text>
        <text x={xy(-72.59, 42.1).x} y={xy(-72.59, 42.1).y} fill="#4e565e" fontSize="16" fontFamily="Barlow Condensed, sans-serif" pointerEvents="none">Springfield</text>
        <text x={xy(-73.25, 42.45).x} y={xy(-73.25, 42.45).y} fill="#4e565e" fontSize="16" fontFamily="Barlow Condensed, sans-serif" pointerEvents="none">Pittsfield</text>
        {caseFiles.map((item, index) => (
          <Pin key={item.id} item={item} index={index} active={item.id === selected.id} onSelect={onSelect} />
        ))}
      </svg>
      <div className="absolute right-3 top-3 flex flex-col gap-2">
        <button type="button" onClick={() => zoom(1)} className="h-9 w-9 rounded-lg bg-card text-lg text-ink">
          +
        </button>
        <button type="button" onClick={() => zoom(-1)} className="h-9 w-9 rounded-lg bg-card text-lg text-ink">
          −
        </button>
      </div>
      <p className="pointer-events-none absolute bottom-3 left-3 text-[10px] uppercase tracking-[0.2em] text-muted">
        Only the jobs on this desk are marked
      </p>
    </div>
  );
}

function Pin({
  item,
  index,
  active,
  onSelect,
}: {
  item: CaseFile;
  index: number;
  active: boolean;
  onSelect: (id: string) => void;
}) {
  const spot = xy(item.lon, item.lat);
  return (
    <g onClick={() => onSelect(item.id)} className="cursor-pointer">
      <circle cx={spot.x} cy={spot.y} r={active ? 18 : 11} fill={active ? "#f9cf51" : "#3ec2ff"} stroke="#f4f7fb" strokeWidth="2" />
      <text
        x={spot.x}
        y={spot.y + 4}
        textAnchor="middle"
        fontSize="12"
        fill={active ? "#1c1604" : "#071422"}
        fontFamily="Barlow Condensed, sans-serif"
        pointerEvents="none"
      >
        {index + 1}
      </text>
      {active ? (
        <text x={spot.x + 22} y={spot.y + 4} fontSize="16" fill="#f4f7fb" fontFamily="Barlow Condensed, sans-serif" pointerEvents="none">
          {item.place}
        </text>
      ) : null}
    </g>
  );
}
