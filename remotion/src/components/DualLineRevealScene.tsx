import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { GraphPoint, TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  secondaryColor: string;
  isLong: boolean;
}

export const DualLineRevealScene: React.FC<Props> = ({
  scene,
  accentColor,
  secondaryColor,
  isLong,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Split points into two series by `series` name (fallback: split half/half)
  const seriesNames: string[] = [];
  for (const p of scene.points) {
    const s = p.series || "";
    if (s && !seriesNames.includes(s)) {
      seriesNames.push(s);
    }
  }

  let seriesA: GraphPoint[];
  let seriesB: GraphPoint[];
  let nameA: string;
  let nameB: string;

  if (seriesNames.length >= 2) {
    nameA = seriesNames[0];
    nameB = seriesNames[1];
    seriesA = scene.points.filter((p) => p.series === nameA);
    seriesB = scene.points.filter((p) => p.series === nameB);
  } else {
    const mid = Math.ceil(scene.points.length / 2);
    seriesA = scene.points.slice(0, mid);
    seriesB = scene.points.slice(mid);
    nameA = seriesA[0]?.sublabel || "Series A";
    nameB = seriesB[0]?.sublabel || "Series B";
  }

  const colorA = seriesA[seriesA.length - 1]?.color || accentColor;
  const colorB = seriesB[seriesB.length - 1]?.color || secondaryColor;

  const chartW = isLong ? 1480 : 900;
  const chartH = isLong ? 450 : 540;
  const padX = 95;
  const padY = 66;

  const buildCoords = (pts: GraphPoint[]) => {
    const vals = pts.map((p) => p.value);
    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const span = Math.max(maxV - minV, 0.001);
    const paddedMin = minV - span * 0.12;
    const paddedMax = maxV + span * 0.12;
    const paddedSpan = Math.max(paddedMax - paddedMin, 0.001);

    return pts.map((p, i) => {
      const x = padX + (i / Math.max(1, pts.length - 1)) * (chartW - padX * 2);
      const y = chartH - padY - ((p.value - paddedMin) / paddedSpan) * (chartH - padY * 2);
      return { x, y, point: p };
    });
  };

  const coordsA = buildCoords(seriesA);
  const coordsB = buildCoords(seriesB);

  const lineA = coordsA.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
  const lineB = coordsB.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");

  const reveal = interpolate(frame, [6, Math.max(30, scene.durationFrames - 28)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const totalLen = 3600;
  const titleSpring = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        padding: isLong ? "60px 120px 120px" : "160px 56px 400px",
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: chartW,
          opacity: titleSpring,
          marginBottom: 20,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 24,
        }}
      >
        <div>
          <div style={{ fontSize: isLong ? 46 : 50, fontWeight: 900, color: "#F8FAFC", lineHeight: 1.1 }}>
            {scene.headline}
          </div>
          {scene.subtitle ? (
            <div style={{ fontSize: isLong ? 24 : 28, color: "#94A3B8", marginTop: 8 }}>
              {scene.subtitle}
            </div>
          ) : null}
        </div>

        {/* Dual legend pills */}
        <div style={{ display: "flex", gap: 16, flexShrink: 0 }}>
          {[
            { label: nameA, color: colorA },
            { label: nameB, color: colorB },
          ].map((item) => (
            <div
              key={item.label}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "8px 18px",
                borderRadius: 999,
                backgroundColor: `${item.color}1A`,
                border: `1.5px solid ${item.color}`,
                color: "#F8FAFC",
                fontSize: isLong ? 22 : 24,
                fontWeight: 800,
              }}
            >
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: "50%",
                  backgroundColor: item.color,
                  boxShadow: `0 0 12px ${item.color}`,
                }}
              />
              {item.label}
            </div>
          ))}
        </div>
      </div>

      <div
        style={{
          backgroundColor: "rgba(15, 23, 42, 0.78)",
          border: "1px solid rgba(255,255,255,0.12)",
          borderRadius: 28,
          padding: 20,
        }}
      >
        <svg width={chartW} height={chartH + 54} viewBox={`0 0 ${chartW} ${chartH + 54}`}>
          {/* Guide lines */}
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const y = padY + t * (chartH - padY * 2);
            return (
              <line
                key={t}
                x1={padX}
                y1={y}
                x2={chartW - padX}
                y2={y}
                stroke="rgba(255,255,255,0.08)"
                strokeWidth="2"
                strokeDasharray="8 8"
              />
            );
          })}

          {/* Series A line */}
          {lineA ? (
            <path
              d={lineA}
              fill="none"
              stroke={colorA}
              strokeWidth="8"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={totalLen}
              strokeDashoffset={totalLen * (1 - reveal)}
            />
          ) : null}

          {/* Series B line */}
          {lineB ? (
            <path
              d={lineB}
              fill="none"
              stroke={colorB}
              strokeWidth="8"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={totalLen}
              strokeDashoffset={totalLen * (1 - reveal)}
            />
          ) : null}

          {/* Series A nodes (labels above) */}
          {coordsA.map((c, idx) => {
            const threshold = idx / Math.max(1, coordsA.length - 1);
            const nodeOpacity = interpolate(reveal, [threshold - 0.05, threshold + 0.05], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            const isLast = idx === coordsA.length - 1;
            return (
              <g key={`a-${idx}`} opacity={nodeOpacity}>
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={isLast ? 13 : 9}
                  fill="#090D16"
                  stroke={colorA}
                  strokeWidth="5"
                />
                <text
                  x={c.x}
                  y={c.y - 22}
                  textAnchor="middle"
                  fill={colorA}
                  fontSize={isLast ? 28 : 23}
                  fontWeight="800"
                >
                  {c.point.display_value || `${c.point.value}`}
                </text>
                <text
                  x={c.x}
                  y={chartH + 28}
                  textAnchor="middle"
                  fill="#94A3B8"
                  fontSize="24"
                  fontWeight="700"
                >
                  {c.point.label}
                </text>
              </g>
            );
          })}

          {/* Series B nodes (labels below so they don't collide with A) */}
          {coordsB.map((c, idx) => {
            const threshold = idx / Math.max(1, coordsB.length - 1);
            const nodeOpacity = interpolate(reveal, [threshold - 0.05, threshold + 0.05], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            const isLast = idx === coordsB.length - 1;
            return (
              <g key={`b-${idx}`} opacity={nodeOpacity}>
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={isLast ? 13 : 9}
                  fill="#090D16"
                  stroke={colorB}
                  strokeWidth="5"
                />
                <text
                  x={c.x}
                  y={c.y + 38}
                  textAnchor="middle"
                  fill={colorB}
                  fontSize={isLast ? 28 : 23}
                  fontWeight="800"
                >
                  {c.point.display_value || `${c.point.value}`}
                </text>
              </g>
            );
          })}
        </svg>
      </div>

      {scene.highlight_label ? (
        <div
          style={{
            marginTop: 24,
            padding: "12px 30px",
            borderRadius: 16,
            backgroundColor: "rgba(250, 204, 21, 0.12)",
            border: "1.5px solid #FACC15",
            color: "#FACC15",
            fontSize: isLong ? 25 : 28,
            fontWeight: 800,
          }}
        >
          {scene.highlight_label}
        </div>
      ) : null}
    </div>
  );
};
