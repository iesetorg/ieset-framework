"use client";

import type { ArchetypeSpec } from "@/lib/quiz-engine";
import { SCHOOL_COMPASS_PINS } from "@/lib/quiz-engine";

export function ArchetypeEmblem({
  emblem,
  accent,
  size = 56,
}: {
  emblem: ArchetypeSpec["emblem"];
  accent: string;
  size?: number;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <rect x="2" y="2" width="60" height="60" rx="10" stroke={accent} strokeOpacity="0.45" strokeWidth="1.5" />
      <rect x="7" y="7" width="50" height="50" rx="6" stroke={accent} strokeOpacity="0.18" strokeDasharray="3 3" />
      {emblem === "prism" && (
        <>
          <polygon points="32,12 50,48 14,48" stroke={accent} strokeWidth="2.2" fill={accent} fillOpacity="0.12" />
          <line x1="32" y1="12" x2="32" y2="48" stroke={accent} strokeWidth="1.4" strokeOpacity="0.7" />
          <circle cx="32" cy="36" r="3" fill={accent} />
        </>
      )}
      {emblem === "vault" && (
        <>
          <circle cx="32" cy="32" r="17" stroke={accent} strokeWidth="2.2" fill={accent} fillOpacity="0.1" />
          <circle cx="32" cy="32" r="7" stroke={accent} strokeWidth="1.6" />
          <line x1="32" y1="15" x2="32" y2="25" stroke={accent} strokeWidth="2" />
          <line x1="32" y1="39" x2="32" y2="49" stroke={accent} strokeWidth="2" />
          <line x1="15" y1="32" x2="25" y2="32" stroke={accent} strokeWidth="2" />
          <line x1="39" y1="32" x2="49" y2="32" stroke={accent} strokeWidth="2" />
        </>
      )}
      {emblem === "radar" && (
        <>
          <circle cx="32" cy="32" r="18" stroke={accent} strokeOpacity="0.35" strokeWidth="1.4" />
          <circle cx="32" cy="32" r="11" stroke={accent} strokeOpacity="0.55" strokeWidth="1.4" />
          <line x1="32" y1="12" x2="32" y2="52" stroke={accent} strokeOpacity="0.3" />
          <line x1="12" y1="32" x2="52" y2="32" stroke={accent} strokeOpacity="0.3" />
          <line x1="32" y1="32" x2="46" y2="20" stroke={accent} strokeWidth="2.4" />
          <circle cx="46" cy="20" r="3" fill={accent} />
        </>
      )}
      {emblem === "bolt" && (
        <polygon
          points="36,12 18,35 31,35 27,52 46,29 33,29"
          stroke={accent}
          strokeWidth="2"
          fill={accent}
          fillOpacity="0.18"
        />
      )}
      {emblem === "anvil" && (
        <>
          <path d="M14 24 H50 L44 34 H20 Z" stroke={accent} strokeWidth="2" fill={accent} fillOpacity="0.14" />
          <rect x="24" y="34" width="16" height="10" stroke={accent} strokeWidth="1.8" />
          <line x1="16" y1="48" x2="48" y2="48" stroke={accent} strokeWidth="2.4" />
        </>
      )}
      {emblem === "spiral" && (
        <>
          <circle cx="32" cy="32" r="17" stroke={accent} strokeWidth="1.8" strokeDasharray="8 4" />
          <circle cx="32" cy="32" r="10" stroke={accent} strokeWidth="1.8" strokeDasharray="5 3" />
          <circle cx="32" cy="32" r="3.5" fill={accent} />
        </>
      )}
      {emblem === "monolith" && (
        <>
          <rect x="20" y="14" width="24" height="36" stroke={accent} strokeWidth="2.2" fill={accent} fillOpacity="0.14" />
          <line x1="20" y1="26" x2="44" y2="26" stroke={accent} strokeWidth="1.5" />
          <line x1="20" y1="38" x2="44" y2="38" stroke={accent} strokeWidth="1.5" />
        </>
      )}
      {emblem === "scales" && (
        <>
          <line x1="32" y1="14" x2="32" y2="48" stroke={accent} strokeWidth="2" />
          <line x1="16" y1="24" x2="48" y2="24" stroke={accent} strokeWidth="2" />
          <line x1="22" y1="48" x2="42" y2="48" stroke={accent} strokeWidth="2.2" />
          <circle cx="16" cy="32" r="4" stroke={accent} strokeWidth="1.6" />
          <circle cx="48" cy="32" r="4" stroke={accent} strokeWidth="1.6" />
        </>
      )}
    </svg>
  );
}

export function BeliefsCompassSVG({
  marketAxis,
  orthodoxyAxis,
  accent,
  preview = false,
}: {
  marketAxis: number;
  orthodoxyAxis: number;
  accent: string;
  preview?: boolean;
}) {
  const size = 340;
  const pad = 42;
  const inner = size - pad * 2;
  const mapX = (v: number) => pad + ((v + 100) / 200) * inner;
  const mapY = (v: number) => pad + ((100 - v) / 200) * inner;
  const ux = mapX(marketAxis);
  const uy = mapY(orthodoxyAxis);

  return (
    <svg
      viewBox={`0 0 ${size} ${size}`}
      className="w-full max-w-[360px] select-none"
      role="img"
      aria-label={`Economic beliefs compass: Market axis ${marketAxis}, Sound money axis ${orthodoxyAxis}`}
    >
      {/* Quadrant subtle shading */}
      <rect x={pad + inner / 2} y={pad} width={inner / 2} height={inner / 2} fill="#10b981" fillOpacity="0.06" />
      <rect x={pad} y={pad + inner / 2} width={inner / 2} height={inner / 2} fill="#ef4444" fillOpacity="0.06" />

      {/* Frame & Grid */}
      <rect x={pad} y={pad} width={inner} height={inner} fill="none" stroke="#2a3647" strokeWidth="1.2" />
      <line x1={pad + inner / 4} y1={pad} x2={pad + inner / 4} y2={pad + inner} stroke="#1d2735" strokeDasharray="2 3" />
      <line x1={pad + (3 * inner) / 4} y1={pad} x2={pad + (3 * inner) / 4} y2={pad + inner} stroke="#1d2735" strokeDasharray="2 3" />
      <line x1={pad} y1={pad + inner / 4} x2={pad + inner} y2={pad + inner / 4} stroke="#1d2735" strokeDasharray="2 3" />
      <line x1={pad} y1={pad + (3 * inner) / 4} x2={pad + inner} y2={pad + (3 * inner) / 4} stroke="#1d2735" strokeDasharray="2 3" />

      {/* Center axes */}
      <line x1={pad + inner / 2} y1={pad} x2={pad + inner / 2} y2={pad + inner} stroke="#3c4c63" strokeWidth="1.2" />
      <line x1={pad} y1={pad + inner / 2} x2={pad + inner} y2={pad + inner / 2} stroke="#3c4c63" strokeWidth="1.2" />

      {/* Axis labels */}
      <text x={size / 2} y="18" textAnchor="middle" fill="#94a3b8" fontSize="9.5" fontFamily="SF Mono, Menlo, monospace" letterSpacing="1.2">
        SOUND MONEY &amp; FISCAL RULES ↑
      </text>
      <text x={size / 2} y={size - 12} textAnchor="middle" fill="#94a3b8" fontSize="9.5" fontFamily="SF Mono, Menlo, monospace" letterSpacing="1.2">
        ↓ DEFICIT EXPANSION &amp; SOFT MONEY
      </text>
      <text
        x="14"
        y={size / 2}
        textAnchor="middle"
        fill="#94a3b8"
        fontSize="9.5"
        fontFamily="SF Mono, Menlo, monospace"
        letterSpacing="1.1"
        transform={`rotate(-90 14 ${size / 2})`}
      >
        STATE STEERING
      </text>
      <text
        x={size - 14}
        y={size / 2}
        textAnchor="middle"
        fill="#94a3b8"
        fontSize="9.5"
        fontFamily="SF Mono, Menlo, monospace"
        letterSpacing="1.1"
        transform={`rotate(90 ${size - 14} ${size / 2})`}
      >
        FREE MARKETS
      </text>

      {/* Reference Schools */}
      {SCHOOL_COMPASS_PINS.map((pin) => {
        const px = mapX(pin.x);
        const py = mapY(pin.y);
        return (
          <g key={pin.id}>
            <circle cx={px} cy={py} r="2.8" fill="#64748b" />
            <text
              x={px + (pin.x > 40 ? -5 : 5)}
              y={py + 3}
              textAnchor={pin.x > 40 ? "end" : "start"}
              fill="#7c8ea6"
              fontSize="9"
              fontFamily="SF Mono, Menlo, monospace"
            >
              {pin.label}
            </text>
          </g>
        );
      })}

      {/* User Crosshair */}
      <line x1={ux} y1={pad} x2={ux} y2={pad + inner} stroke={accent} strokeOpacity="0.28" strokeDasharray="3 3" />
      <line x1={pad} y1={uy} x2={pad + inner} y2={uy} stroke={accent} strokeOpacity="0.28" strokeDasharray="3 3" />
      <circle cx={ux} cy={uy} r="13" fill={accent} fillOpacity="0.2" />
      <circle cx={ux} cy={uy} r="6.5" fill={accent} stroke="#0d1117" strokeWidth="2" />
      <rect
        x={ux - (preview ? 26 : 18)}
        y={uy - 28}
        width={preview ? 52 : 36}
        height={15}
        rx={3}
        fill="#0d1117"
        fillOpacity="0.92"
        stroke={accent}
        strokeWidth="1"
      />
      <text
        x={ux}
        y={uy - 17.5}
        textAnchor="middle"
        fill={accent}
        fontSize="9.5"
        fontWeight="700"
        fontFamily="SF Mono, Menlo, monospace"
      >
        {preview ? "SAMPLE" : "YOU"}
      </text>
    </svg>
  );
}
