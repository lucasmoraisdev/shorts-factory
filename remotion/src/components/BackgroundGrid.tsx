import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

interface BackgroundGridProps {
  bgColor: string;
  accentColor: string;
  channelName: string;
  sourceNote?: string;
  isLong: boolean;
}

export const BackgroundGrid: React.FC<BackgroundGridProps> = ({
  bgColor,
  accentColor,
  channelName,
  sourceNote,
  isLong,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

  return (
    <AbsoluteFill
      style={{
        backgroundColor: bgColor,
        backgroundImage: `
          radial-gradient(circle at 50% 18%, ${accentColor}26 0%, transparent 55%),
          linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
          linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)
        `,
        backgroundSize: "100% 100%, 64px 64px, 64px 64px",
        fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif",
      }}
    >
      {/* Top progress bar */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: isLong ? 6 : 8,
          backgroundColor: "rgba(255,255,255,0.08)",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${progress * 100}%`,
            background: `linear-gradient(90deg, ${accentColor}, #38BDF8)`,
            boxShadow: `0 0 18px ${accentColor}`,
          }}
        />
      </div>

      {/* Top channel pill */}
      <div
        style={{
          position: "absolute",
          top: isLong ? 32 : 84,
          left: isLong ? 56 : 56,
          display: "flex",
          alignItems: "center",
          gap: 12,
          padding: "10px 22px",
          borderRadius: 999,
          backgroundColor: "rgba(255,255,255,0.06)",
          border: "1px solid rgba(255,255,255,0.12)",
        }}
      >
        <div
          style={{
            width: 12,
            height: 12,
            borderRadius: 999,
            backgroundColor: accentColor,
            boxShadow: `0 0 12px ${accentColor}`,
          }}
        />
        <span
          style={{
            color: "#E2E8F0",
            fontSize: isLong ? 22 : 26,
            fontWeight: 700,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
          }}
        >
          {channelName}
        </span>
      </div>

      {/* Source note footer */}
      {sourceNote ? (
        <div
          style={{
            position: "absolute",
            bottom: isLong ? 28 : 110,
            left: 56,
            right: isLong ? 56 : 160,
            color: "rgba(148,163,184,0.75)",
            fontSize: isLong ? 18 : 22,
            fontWeight: 500,
            letterSpacing: "0.02em",
          }}
        >
          {sourceNote}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
