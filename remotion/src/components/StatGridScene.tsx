import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const StatGridScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pts = scene.points.slice(0, 4);
  const titleSpring = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const cols = pts.length === 3 ? 3 : 2;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: isLong ? "70px 130px 130px" : "170px 56px 390px",
      }}
    >
      <div
        style={{
          opacity: titleSpring,
          transform: `translateY(${interpolate(titleSpring, [0, 1], [20, 0])}px)`,
          marginBottom: isLong ? 34 : 40,
          textAlign: "center",
        }}
      >
        <div style={{ fontSize: isLong ? 46 : 50, fontWeight: 900, color: "#F8FAFC", lineHeight: 1.12 }}>
          {scene.headline}
        </div>
        {scene.subtitle ? (
          <div style={{ fontSize: isLong ? 25 : 28, color: "#94A3B8", marginTop: 10 }}>
            {scene.subtitle}
          </div>
        ) : null}
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: isLong ? `repeat(${cols}, 1fr)` : "1fr",
          gap: isLong ? 26 : 20,
          width: "100%",
        }}
      >
        {pts.map((pt, idx) => {
          const cardSpring = spring({
            frame: Math.max(0, frame - idx * 8),
            fps,
            config: { damping: 14, stiffness: 110 },
          });
          const color = pt.color || accentColor;

          return (
            <div
              key={`${pt.label}-${idx}`}
              style={{
                borderRadius: 24,
                padding: isLong ? "34px 36px" : "26px 28px",
                backgroundColor: "rgba(15, 23, 42, 0.86)",
                border: `2px solid ${color}AA`,
                boxShadow: `0 0 30px ${color}24`,
                position: "relative",
                overflow: "hidden",
                opacity: cardSpring,
                transform: `translateY(${interpolate(cardSpring, [0, 1], [26, 0])}px) scale(${interpolate(
                  cardSpring,
                  [0, 1],
                  [0.95, 1]
                )})`,
              }}
            >
              {/* Top glowing accent bar */}
              <div
                style={{
                  position: "absolute",
                  top: 0,
                  left: 0,
                  right: 0,
                  height: 6,
                  backgroundColor: color,
                  boxShadow: `0 0 18px ${color}`,
                }}
              />

              <div
                style={{
                  fontSize: isLong ? 22 : 24,
                  fontWeight: 800,
                  color: "#94A3B8",
                  textTransform: "uppercase",
                  letterSpacing: "0.12em",
                }}
              >
                {pt.label}
              </div>

              <div
                style={{
                  fontSize: isLong ? 74 : 68,
                  fontWeight: 900,
                  color,
                  marginTop: 10,
                  lineHeight: 1.05,
                  textShadow: `0 0 28px ${color}44`,
                }}
              >
                {pt.display_value || `${pt.value}${scene.unit || ""}`}
              </div>

              {pt.sublabel ? (
                <div style={{ fontSize: isLong ? 22 : 24, color: "#CBD5E1", marginTop: 10, lineHeight: 1.25 }}>
                  {pt.sublabel}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>

      {scene.highlight_label ? (
        <div
          style={{
            marginTop: 30,
            textAlign: "center",
            fontSize: isLong ? 26 : 30,
            fontWeight: 800,
            color: "#FACC15",
          }}
        >
          {scene.highlight_label}
        </div>
      ) : null}
    </div>
  );
};
