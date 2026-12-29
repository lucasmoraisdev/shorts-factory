import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const HookCounterScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const point = scene.points[0] || { label: "", value: 0 };
  const color = point.color || accentColor;

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const countProgress = interpolate(frame, [4, Math.min(38, scene.durationFrames - 8)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const animatedVal = point.value * countProgress;
  const formattedNumber =
    countProgress >= 0.99 && point.display_value
      ? point.display_value
      : `${Number.isInteger(point.value) ? Math.round(animatedVal).toLocaleString() : animatedVal.toFixed(1)}${scene.unit || ""}`;

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: isLong ? "0 140px" : "0 64px",
        paddingBottom: isLong ? 60 : 220,
        transform: `translateY(${interpolate(enter, [0, 1], [40, 0])}px)`,
        opacity: enter,
      }}
    >
      {scene.highlight_label ? (
        <div
          style={{
            padding: "10px 28px",
            borderRadius: 999,
            backgroundColor: `${color}22`,
            border: `2px solid ${color}`,
            color,
            fontSize: isLong ? 24 : 30,
            fontWeight: 800,
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            marginBottom: 30,
          }}
        >
          {scene.highlight_label}
        </div>
      ) : null}

      <div
        style={{
          fontSize: isLong ? 156 : 168,
          fontWeight: 900,
          lineHeight: 1.0,
          color,
          textShadow: `0 0 50px ${color}66`,
          letterSpacing: "-0.03em",
          marginBottom: 28,
          textAlign: "center",
        }}
      >
        {formattedNumber}
      </div>

      <div
        style={{
          fontSize: isLong ? 54 : 58,
          fontWeight: 800,
          color: "#F8FAFC",
          textAlign: "center",
          lineHeight: 1.15,
          maxWidth: isLong ? 1200 : 920,
        }}
      >
        {scene.headline}
      </div>

      {scene.subtitle ? (
        <div
          style={{
            marginTop: 22,
            fontSize: isLong ? 30 : 34,
            fontWeight: 500,
            color: "#94A3B8",
            textAlign: "center",
            maxWidth: 880,
          }}
        >
          {scene.subtitle}
        </div>
      ) : null}
    </div>
  );
};
