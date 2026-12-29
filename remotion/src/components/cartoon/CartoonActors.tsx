import React, { useMemo } from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { WordTiming } from "../../types";
import { buildCaptionChunks } from "../KineticCaptions";

export const INK = "#141824";

export const RetroSkyAndClouds: React.FC<{ frame: number; width?: number }> = ({
  frame,
  width = 1080,
}) => {
  const cloud1X = ((frame * 1.4) % (width + 320)) - 160;
  const cloud2X = ((frame * 0.9 + 520) % (width + 340)) - 170;
  const cloud3X = ((frame * 1.1 + 840) % (width + 300)) - 150;
  const sunRot = frame * 0.6;
  const birdX = ((frame * 3.2 + 120) % (width + 260)) - 130;
  const birdFlap = Math.sin(frame * 0.35) * 8;

  return (
    <g>
      <defs>
        <linearGradient id="retroSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#4FC3F7" />
          <stop offset="65%" stopColor="#A7E8FF" />
          <stop offset="100%" stopColor="#FEF3C7" />
        </linearGradient>
      </defs>
      <rect x={0} y={0} width={width} height={950} fill="url(#retroSky)" />

      {/* Retro rotating sun */}
      <g transform={`translate(${width - 170}, 210) rotate(${sunRot})`}>
        {Array.from({ length: 12 }).map((_, i) => (
          <line
            key={i}
            x1={0}
            y1={-95}
            x2={0}
            y2={-72}
            stroke="#F59E0B"
            strokeWidth={9}
            strokeLinecap="round"
            transform={`rotate(${i * 30})`}
          />
        ))}
        <circle r={56} fill="#FDE047" stroke={INK} strokeWidth={5} />
      </g>

      {/* Fluffy drifting cartoon clouds */}
      {[
        { x: cloud1X, y: 270, s: 1.0 },
        { x: cloud2X, y: 390, s: 0.8 },
        { x: cloud3X, y: 205, s: 0.68 },
      ].map((c, idx) => (
        <g key={idx} transform={`translate(${c.x}, ${c.y}) scale(${c.s})`}>
          <path
            d="M -90 25 C -115 25 -120 -12 -90 -18 C -85 -50 -40 -58 -22 -36 C -4 -66 50 -62 62 -28 C 96 -28 106 25 74 25 Z"
            fill="#FFFDF5"
            stroke={INK}
            strokeWidth={5}
            strokeLinejoin="round"
          />
        </g>
      ))}

      {/* Flying cartoon seagull */}
      <g transform={`translate(${birdX}, 315)`}>
        <path
          d={`M -26 ${birdFlap} Q -13 -14 0 0 Q 13 -14 26 ${birdFlap}`}
          fill="none"
          stroke={INK}
          strokeWidth={5}
          strokeLinecap="round"
        />
      </g>
    </g>
  );
};

export const AnimatedRiver: React.FC<{
  frame: number;
  y: number;
  height: number;
  width?: number;
}> = ({ frame, y, height, width = 1080 }) => {
  const shift1 = (frame * 3.5) % 180;
  const shift2 = (frame * 2.1) % 180;
  const fishX = ((frame * 2.6 + 200) % (width + 160)) - 80;
  const fishY = y + Math.min(180, height * 0.48) + Math.sin(frame * 0.14) * 14;

  const wavePath = (offset: number, amp: number, baseY: number) => {
    let d = `M ${-180 + offset} ${baseY}`;
    for (let x = -180 + offset; x <= width + 180; x += 90) {
      d += ` Q ${x + 45} ${baseY - amp} ${x + 90} ${baseY}`;
    }
    d += ` L ${width + 180} ${baseY + height + 60} L -180 ${baseY + height + 60} Z`;
    return d;
  };

  return (
    <g>
      <path d={wavePath(shift2, 16, y - 6)} fill="#0284C7" stroke={INK} strokeWidth={5} />
      <path d={wavePath(shift1, 20, y + 8)} fill="#22B8E6" fillOpacity={0.92} stroke={INK} strokeWidth={5} />

      {/* Little cartoon orange fish swimming */}
      <g transform={`translate(${fishX}, ${fishY})`}>
        <polygon points="-28,0 -44,-14 -44,14" fill="#FB923C" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
        <ellipse cx={0} cy={0} rx={26} ry={14} fill="#F97316" stroke={INK} strokeWidth={4} />
        <circle cx={12} cy={-3} r={4} fill="#FFFFFF" stroke={INK} strokeWidth={2} />
        <circle cx={13} cy={-3} r={2} fill={INK} />
      </g>
    </g>
  );
};

export const EarthStrata: React.FC<{ y: number; width?: number; height?: number }> = ({
  y,
  width = 1080,
  height = 760,
}) => {
  return (
    <g>
      {/* Riverbed sand */}
      <rect x={0} y={y} width={width} height={110} fill="#E5B26B" stroke={INK} strokeWidth={5} />
      {/* Clay layer */}
      <rect x={0} y={y + 110} width={width} height={150} fill="#B46243" stroke={INK} strokeWidth={5} />
      {/* Solid bedrock */}
      <rect x={0} y={y + 260} width={width} height={height} fill="#5C6B7C" stroke={INK} strokeWidth={5} />
      {/* Cartoon rock cracks */}
      <path
        d={`M 120 ${y + 320} L 175 ${y + 365} L 145 ${y + 420} M 680 ${y + 300} L 730 ${y + 355} L 790 ${y + 340} M 390 ${y + 450} L 455 ${y + 490}`}
        fill="none"
        stroke="#334155"
        strokeWidth={6}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {/* Pebbles in sand */}
      {[120, 290, 480, 720, 910].map((px, i) => (
        <ellipse
          key={i}
          cx={px}
          cy={y + 52 + (i % 2) * 20}
          rx={18}
          ry={10}
          fill="#C58E4A"
          stroke={INK}
          strokeWidth={3}
        />
      ))}
    </g>
  );
};

export const CartoonWorker: React.FC<{
  x: number;
  y: number;
  frame: number;
  facing?: 1 | -1;
  scale?: number;
}> = ({ x, y, frame, facing = 1, scale = 1 }) => {
  const walk = Math.sin(frame * 0.35);
  const bounce = Math.abs(Math.cos(frame * 0.35)) * 7;
  const legA = walk * 16;
  const legB = -walk * 16;
  const armWave = Math.sin(frame * 0.28) * 18;

  return (
    <g transform={`translate(${x}, ${y - bounce}) scale(${facing * scale}, ${scale})`}>
      {/* Legs */}
      <line x1={-6} y1={0} x2={-6 + legA} y2={30} stroke={INK} strokeWidth={9} strokeLinecap="round" />
      <line x1={8} y1={0} x2={8 + legB} y2={30} stroke={INK} strokeWidth={9} strokeLinecap="round" />
      {/* Boots */}
      <ellipse cx={-4 + legA} cy={32} rx={11} ry={6} fill="#78350F" stroke={INK} strokeWidth={3.5} />
      <ellipse cx={10 + legB} cy={32} rx={11} ry={6} fill="#78350F" stroke={INK} strokeWidth={3.5} />
      {/* Overalls body */}
      <rect x={-18} y={-44} width={36} height={46} rx={12} fill="#2563EB" stroke={INK} strokeWidth={4.5} />
      {/* High-vis vest stripes */}
      <rect x={-16} y={-38} width={32} height={24} rx={4} fill="#F97316" stroke={INK} strokeWidth={3.5} />
      <line x1={-15} y1={-26} x2={15} y2={-26} stroke="#FEF08A" strokeWidth={5} />
      {/* Swinging arm */}
      <line x1={14} y1={-32} x2={34} y2={-22 - armWave * 0.5} stroke="#FDBA74" strokeWidth={8} strokeLinecap="round" />
      <line x1={14} y1={-32} x2={34} y2={-22 - armWave * 0.5} stroke={INK} strokeWidth={3} strokeLinecap="round" />
      {/* Head */}
      <circle cx={0} cy={-64} r={20} fill="#FED7AA" stroke={INK} strokeWidth={4.5} />
      {/* Cartoon eyes & grin */}
      <circle cx={6} cy={-66} r={3.5} fill={INK} />
      <circle cx={14} cy={-66} r={3.5} fill={INK} />
      <path d="M 4 -56 Q 10 -50 15 -56" fill="none" stroke={INK} strokeWidth={3} strokeLinecap="round" />
      {/* Yellow hard hat */}
      <path d="M -23 -70 C -22 -96 22 -96 23 -70 Z" fill="#FACC15" stroke={INK} strokeWidth={4.5} />
      <rect x={-26} y={-73} width={54} height={9} rx={4} fill="#EAB308" stroke={INK} strokeWidth={4} />
    </g>
  );
};

export const CartoonCar: React.FC<{
  x: number;
  y: number;
  color: string;
  frame: number;
  scale?: number;
}> = ({ x, y, color, frame, scale = 1 }) => {
  const bounce = Math.sin(frame * 0.6) * 2.5;
  const wheelRot = frame * 16;
  return (
    <g transform={`translate(${x}, ${y + bounce}) scale(${scale})`}>
      {/* Retro car body */}
      <path
        d="M -46 0 L -46 -22 Q -46 -32 -30 -32 L -18 -54 Q -10 -62 12 -62 L 26 -62 Q 38 -62 42 -32 L 56 -30 Q 64 -28 64 -16 L 64 0 Z"
        fill={color}
        stroke={INK}
        strokeWidth={5}
        strokeLinejoin="round"
      />
      {/* Windows */}
      <path d="M -14 -34 L -6 -52 L 26 -52 L 32 -34 Z" fill="#E0F2FE" stroke={INK} strokeWidth={4} />
      {/* Headlight */}
      <circle cx={58} cy={-18} r={6} fill="#FEF08A" stroke={INK} strokeWidth={3} />
      {/* Wheels */}
      {[-24, 34].map((wx, idx) => (
        <g key={idx} transform={`translate(${wx}, 4) rotate(${wheelRot})`}>
          <circle r={15} fill="#1F2937" stroke={INK} strokeWidth={4} />
          <circle r={6} fill="#E5E7EB" stroke={INK} strokeWidth={3} />
        </g>
      ))}
    </g>
  );
};

export const CartoonPuff: React.FC<{ x: number; y: number; progress: number }> = ({
  x,
  y,
  progress,
}) => {
  if (progress <= 0 || progress >= 1) return null;
  const s = interpolate(progress, [0, 0.4, 1], [0.2, 1.15, 1.5]);
  const op = interpolate(progress, [0, 0.3, 1], [1, 0.9, 0]);
  return (
    <g transform={`translate(${x}, ${y}) scale(${s})`} opacity={op}>
      <circle cx={-28} cy={0} r={22} fill="#FFFBEB" stroke={INK} strokeWidth={4} />
      <circle cx={26} cy={-4} r={20} fill="#FFFBEB" stroke={INK} strokeWidth={4} />
      <circle cx={0} cy={-18} r={24} fill="#FEF3C7" stroke={INK} strokeWidth={4} />
    </g>
  );
};

export const RetroCaptions: React.FC<{
  words: WordTiming[];
  highlightColor: string;
  isLong: boolean;
}> = ({ words, highlightColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const now = frame / fps;

  const chunkSize = isLong ? 5 : 3;
  const chunks = useMemo(() => buildCaptionChunks(words, chunkSize), [words, chunkSize]);

  if (!chunks.length) return null;

  let activeChunk: WordTiming[] | null = null;
  let activeIdx = -1;

  for (let i = 0; i < chunks.length; i++) {
    const chunk = chunks[i];
    const chunkStart = chunk[0].start;
    const rawEnd = chunk[chunk.length - 1].end + 0.16;
    const nextStart = i + 1 < chunks.length ? chunks[i + 1][0].start : null;
    const chunkEnd = nextStart !== null ? Math.min(rawEnd, Math.max(chunk[chunk.length - 1].end, nextStart - 0.02)) : rawEnd;

    if (now >= chunkStart - 0.03 && now <= chunkEnd) {
      activeChunk = chunk;
      activeIdx = chunk.findIndex((w) => now >= w.start - 0.03 && now <= w.end + 0.08);
      if (activeIdx === -1) {
        activeIdx = chunk.reduce((best, w, idx) => (now >= w.start ? idx : best), 0);
      }
      break;
    }
  }

  if (!activeChunk) return null;

  return (
    <div
      style={{
        position: "absolute",
        bottom: isLong ? 66 : 250,
        left: 48,
        right: 48,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: 16,
          padding: "16px 28px",
          borderRadius: 24,
          backgroundColor: "rgba(20, 24, 36, 0.84)",
          border: "5px solid #141824",
          boxShadow: "0 10px 0 rgba(20, 24, 36, 0.55)",
        }}
      >
        {activeChunk.map((w, idx) => {
          const isCurrent = idx === activeIdx;
          return (
            <span
              key={`${w.word}-${idx}`}
              style={{
                fontSize: isLong ? 46 : 62,
                fontWeight: 900,
                textTransform: "uppercase",
                color: isCurrent ? highlightColor : "#FFFFFF",
                transform: isCurrent ? "scale(1.1) rotate(-1.5deg)" : "scale(1)",
                WebkitTextStroke: "3px #141824",
                paintOrder: "stroke fill",
                textShadow: "4px 5px 0 #141824",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
