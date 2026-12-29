import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const LineChartRevealScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pts = scene.points;
  const chartW = isLong ? 1480 : 900;
  const chartH = isLong ? 460 : 560;
  const padX = 70;
  const padY = 60;

  const vals = pts.map((p) => p.value);
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(maxV - minV, 0.001);

  const coords = pts.map((p, i) => {
    const x = padX + (i / Math.max(1, pts.length - 1)) * (chartW - padX * 2);
    const y = chartH - padY - ((p.value - minV) / span) * (chartH - padY * 2);
    return { x, y, point: p };
  });

  const lineD = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
  const areaD = `${lineD} L ${coords[coords.length - 1].x} ${chartH - padY} L ${coords[0].x} ${chartH - padY} Z`;

  const reveal = interpolate(frame, [6, Math.max(24, scene.durationFrames - 22)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const strokeColor = pts[pts.length - 1]?.color || accentColor;
  const totalLen = 3200;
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
        padding: isLong ? "70px 120px 120px" : "170px 56px 400px",
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: chartW,
          opacity: titleSpring,
          marginBottom: 32,
        }}
      >
        <div style={{ fontSize: isLong ? 48 : 54, fontWeight: 900, color: "#F8FAFC", lineHeight: 1.12 }}>
          {scene.headline}
        </div>
        {scene.subtitle ? (
          <div style={{ fontSize: isLong ? 26 : 30, color: "#94A3B8", marginTop: 10 }}>
            {scene.subtitle}
          </div>
        ) : null}
      </div>

      <div
        style={{
          backgroundColor: "rgba(15, 23, 42, 0.72)",
          border: "1px solid rgba(255,255,255,0.12)",
          borderRadius: 28,
          padding: 24,
        }}
      >
        <svg width={chartW} height={chartH + 54} viewBox={`0 0 ${chartW} ${chartH + 54}`}>
          <defs>
            <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={strokeColor} stopOpacity="0.38" />
              <stop offset="100%" stopColor={strokeColor} stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Horizontal guide lines */}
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

          {/* Area fill */}
          <path d={areaD} fill="url(#areaGrad)" opacity={reveal} />

          {/* Main animated line */}
          <path
            d={lineD}
            fill="none"
            stroke={strokeColor}
            strokeWidth="8"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeDasharray={totalLen}
            strokeDashoffset={totalLen * (1 - reveal)}
          />

          {/* Data nodes + labels */}
          {coords.map((c, idx) => {
            const threshold = idx / Math.max(1, coords.length - 1);
            const nodeOpacity = interpolate(reveal, [threshold - 0.05, threshold + 0.05], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            });
            const isLast = idx === coords.length - 1;
            const nodeColor = c.point.color || strokeColor;
            return (
              <g key={idx} opacity={nodeOpacity}>
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={isLast ? 14 : 10}
                  fill="#090D16"
                  stroke={nodeColor}
                  strokeWidth="6"
                />
                <text
                  x={c.x}
                  y={c.y - 24}
                  textAnchor="middle"
                  fill={isLast ? nodeColor : "#F8FAFC"}
                  fontSize={isLast ? 30 : 25}
                  fontWeight="800"
                >
                  {c.point.display_value || `${c.point.value}${scene.unit || ""}`}
                </text>
                <text
                  x={c.x}
                  y={chartH + 26}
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
        </svg>
      </div>

      {scene.highlight_label ? (
        <div
          style={{
            marginTop: 28,
            padding: "12px 30px",
            borderRadius: 16,
            backgroundColor: `${strokeColor}20`,
            border: `1.5px solid ${strokeColor}`,
            color: strokeColor,
            fontSize: isLong ? 26 : 30,
            fontWeight: 800,
          }}
        >
          {scene.highlight_label}
        </div>
      ) : null}
    </div>
  );
};
