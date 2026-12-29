import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  secondaryColor: string;
  isLong: boolean;
}

export const SplitComparisonScene: React.FC<Props> = ({
  scene,
  accentColor,
  secondaryColor,
  isLong,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const left = scene.points[0] || { label: "A", value: 0 };
  const right = scene.points[1] || { label: "B", value: 0 };

  const cardA = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const cardB = spring({ frame: Math.max(0, frame - 10), fps, config: { damping: 14, stiffness: 120 } });

  const colorA = left.color || accentColor;
  const colorB = right.color || secondaryColor;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: isLong ? "80px 120px 130px" : "180px 64px 410px",
      }}
    >
      <div
        style={{
          fontSize: isLong ? 48 : 54,
          fontWeight: 900,
          color: "#F8FAFC",
          textAlign: "center",
          marginBottom: isLong ? 42 : 48,
          lineHeight: 1.12,
        }}
      >
        {scene.headline}
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: isLong ? "row" : "column",
          gap: 28,
          alignItems: "stretch",
        }}
      >
        {[
          { item: left, color: colorA, anim: cardA },
          { item: right, color: colorB, anim: cardB },
        ].map(({ item, color, anim }, idx) => (
          <div
            key={idx}
            style={{
              flex: 1,
              borderRadius: 28,
              padding: isLong ? "48px 40px" : "44px 36px",
              backgroundColor: "rgba(15, 23, 42, 0.85)",
              border: `2px solid ${color}`,
              boxShadow: `0 0 36px ${color}33`,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              transform: `scale(${interpolate(anim, [0, 1], [0.9, 1])})`,
              opacity: anim,
            }}
          >
            <div
              style={{
                fontSize: isLong ? 30 : 34,
                fontWeight: 800,
                color: "#CBD5E1",
                textTransform: "uppercase",
                letterSpacing: "0.08em",
              }}
            >
              {item.label}
            </div>
            <div
              style={{
                fontSize: isLong ? 92 : 102,
                fontWeight: 900,
                color,
                marginTop: 14,
                lineHeight: 1.05,
              }}
            >
              {item.display_value || `${item.value}${scene.unit || ""}`}
            </div>
            {item.sublabel ? (
              <div style={{ fontSize: isLong ? 24 : 28, color: "#94A3B8", marginTop: 12, textAlign: "center" }}>
                {item.sublabel}
              </div>
            ) : null}
          </div>
        ))}
      </div>

      {scene.highlight_label ? (
        <div
          style={{
            marginTop: 34,
            textAlign: "center",
            fontSize: isLong ? 28 : 34,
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
