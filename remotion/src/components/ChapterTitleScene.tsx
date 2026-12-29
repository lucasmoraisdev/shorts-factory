import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const ChapterTitleScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pt = scene.points[0];
  const color = pt?.color || accentColor;

  const badgeSpring = spring({ frame, fps, config: { damping: 14, stiffness: 110 } });
  const titleSpring = spring({ frame: Math.max(0, frame - 8), fps, config: { damping: 15, stiffness: 100 } });
  const subSpring = spring({ frame: Math.max(0, frame - 16), fps, config: { damping: 16, stiffness: 100 } });
  const lineWidth = interpolate(frame, [4, 34], [0, isLong ? 520 : 340], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const glowPulse = 0.25 + 0.12 * Math.sin(frame * 0.08);

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: isLong ? "0 160px 80px" : "0 64px 220px",
        position: "relative",
      }}
    >
      {/* Subtle radial spotlight */}
      <div
        style={{
          position: "absolute",
          width: isLong ? 900 : 620,
          height: isLong ? 480 : 480,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${color}${Math.round(glowPulse * 255)
            .toString(16)
            .padStart(2, "0")} 0%, transparent 70%)`,
          filter: "blur(30px)",
          pointerEvents: "none",
        }}
      />

      {/* Chapter pill */}
      {scene.highlight_label ? (
        <div
          style={{
            opacity: badgeSpring,
            transform: `translateY(${interpolate(badgeSpring, [0, 1], [24, 0])}px)`,
            padding: "12px 34px",
            borderRadius: 999,
            backgroundColor: `${color}1F`,
            border: `2px solid ${color}`,
            color,
            fontSize: isLong ? 26 : 30,
            fontWeight: 900,
            letterSpacing: "0.22em",
            textTransform: "uppercase",
            marginBottom: 28,
            boxShadow: `0 0 28px ${color}40`,
          }}
        >
          {scene.highlight_label}
        </div>
      ) : null}

      {/* Era date stamp */}
      {pt?.display_value ? (
        <div
          style={{
            opacity: badgeSpring,
            fontSize: isLong ? 42 : 46,
            fontWeight: 800,
            color: "#94A3B8",
            letterSpacing: "0.14em",
            marginBottom: 16,
          }}
        >
          {pt.display_value}
        </div>
      ) : null}

      {/* Main chapter headline */}
      <div
        style={{
          opacity: titleSpring,
          transform: `translateY(${interpolate(titleSpring, [0, 1], [32, 0])}px)`,
          fontSize: isLong ? 88 : 74,
          fontWeight: 900,
          color: "#F8FAFC",
          textAlign: "center",
          lineHeight: 1.08,
          maxWidth: isLong ? 1400 : 920,
          letterSpacing: "-0.02em",
          textShadow: `0 6px 40px rgba(0,0,0,0.55)`,
        }}
      >
        {scene.headline}
      </div>

      {/* Animated accent divider */}
      <div
        style={{
          width: lineWidth,
          height: 5,
          borderRadius: 999,
          background: `linear-gradient(90deg, transparent, ${color}, transparent)`,
          marginTop: 34,
          marginBottom: 30,
          boxShadow: `0 0 24px ${color}88`,
        }}
      />

      {/* Subtitle */}
      {scene.subtitle ? (
        <div
          style={{
            opacity: subSpring,
            transform: `translateY(${interpolate(subSpring, [0, 1], [18, 0])}px)`,
            fontSize: isLong ? 34 : 36,
            fontWeight: 600,
            color: "#CBD5E1",
            textAlign: "center",
            maxWidth: isLong ? 1150 : 860,
            lineHeight: 1.3,
          }}
        >
          {scene.subtitle}
        </div>
      ) : null}
    </div>
  );
};
