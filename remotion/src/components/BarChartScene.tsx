import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const BarChartScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const maxVal = Math.max(...scene.points.map((p) => Math.abs(p.value)), 1);
  const titleSpring = spring({ frame, fps, config: { damping: 16, stiffness: 130 } });

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: isLong ? "80px 140px 120px" : "180px 64px 420px",
      }}
    >
      <div
        style={{
          opacity: titleSpring,
          transform: `translateY(${interpolate(titleSpring, [0, 1], [24, 0])}px)`,
          marginBottom: isLong ? 38 : 54,
        }}
      >
        <div
          style={{
            fontSize: isLong ? 48 : 54,
            fontWeight: 900,
            color: "#F8FAFC",
            lineHeight: 1.12,
          }}
        >
          {scene.headline}
        </div>
        {scene.subtitle ? (
          <div style={{ fontSize: isLong ? 26 : 30, color: "#94A3B8", marginTop: 12 }}>
            {scene.subtitle}
          </div>
        ) : null}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: isLong ? 24 : 32 }}>
        {scene.points.map((pt, idx) => {
          const barSpring = spring({
            frame: Math.max(0, frame - idx * 6),
            fps,
            config: { damping: 16, stiffness: 90 },
          });
          const pct = Math.max(8, (Math.abs(pt.value) / maxVal) * 100 * barSpring);
          const barColor = pt.color || accentColor;
          const isHighlight =
            scene.highlight_label &&
            pt.label.toLowerCase().includes(scene.highlight_label.toLowerCase());

          return (
            <div key={`${pt.label}-${idx}`} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                <span
                  style={{
                    fontSize: isLong ? 28 : 34,
                    fontWeight: isHighlight ? 900 : 700,
                    color: isHighlight ? barColor : "#E2E8F0",
                  }}
                >
                  {pt.label}
                  {pt.sublabel ? (
                    <span style={{ color: "#94A3B8", fontWeight: 500, fontSize: isLong ? 22 : 26 }}>
                      {" "}
                      — {pt.sublabel}
                    </span>
                  ) : null}
                </span>
                <span
                  style={{
                    fontSize: isLong ? 30 : 38,
                    fontWeight: 900,
                    color: barColor,
                  }}
                >
                  {pt.display_value || `${pt.value}${scene.unit || ""}`}
                </span>
              </div>

              <div
                style={{
                  width: "100%",
                  height: isLong ? 42 : 52,
                  borderRadius: 14,
                  backgroundColor: "rgba(255,255,255,0.07)",
                  overflow: "hidden",
                  border: isHighlight ? `2px solid ${barColor}` : "1px solid rgba(255,255,255,0.08)",
                }}
              >
                <div
                  style={{
                    width: `${pct}%`,
                    height: "100%",
                    borderRadius: 12,
                    background: `linear-gradient(90deg, ${barColor}CC, ${barColor})`,
                    boxShadow: `0 0 24px ${barColor}55`,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
