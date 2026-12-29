import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  secondaryColor: string;
  isLong: boolean;
}

function formatAnimatedNumber(val: number, unit: string): string {
  const abs = Math.abs(val);
  let formatted: string;
  if (abs >= 1_000_000_000) {
    formatted = `${(val / 1_000_000_000).toFixed(2)}B`;
  } else if (abs >= 1_000_000) {
    formatted = `${(val / 1_000_000).toFixed(2)}M`;
  } else if (abs >= 1000) {
    formatted = Math.round(val).toLocaleString("en-US");
  } else if (abs >= 10) {
    formatted = val.toFixed(1);
  } else {
    formatted = val.toFixed(2);
  }
  return `${formatted}${unit}`;
}

export const ProgressEraCounterScene: React.FC<Props> = ({
  scene,
  accentColor,
  secondaryColor,
  isLong,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const points =
    scene.points.length > 0
      ? scene.points
      : [{ label: "START", value: 0, display_value: "0" }];

  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 115 } });

  // Continuous progression across almost the entire scene duration
  const endFrame = Math.max(24, scene.durationFrames - 18);
  const progress = interpolate(frame, [4, endFrame], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const segments = Math.max(1, points.length - 1);
  const scaledIdx = progress * segments;
  const activeIdx = Math.min(points.length - 1, Math.floor(scaledIdx + 0.0001));
  const nextIdx = Math.min(points.length - 1, activeIdx + 1);
  const localT = scaledIdx - Math.floor(scaledIdx);

  const currentPt = points[activeIdx];
  const nextPt = points[nextIdx];
  const finalPt = points[points.length - 1];

  const interpolatedValue =
    activeIdx === nextIdx
      ? currentPt.value
      : currentPt.value + (nextPt.value - currentPt.value) * localT;

  const isComplete = progress >= 0.985;
  const activeDisplay =
    isComplete && finalPt.display_value
      ? finalPt.display_value
      : formatAnimatedNumber(interpolatedValue, scene.unit || "");

  const activeColor = currentPt.color || secondaryColor || accentColor;
  const goldColor = "#FACC15";

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: isLong ? "74px 130px 136px" : "170px 56px 395px",
        opacity: enter,
      }}
    >
      {/* Top Header + Active Era Pill */}
      <div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 14,
            marginBottom: isLong ? 16 : 22,
          }}
        >
          {scene.highlight_label ? (
            <div
              style={{
                padding: isLong ? "7px 20px" : "9px 22px",
                borderRadius: 999,
                backgroundColor: `${accentColor}22`,
                border: `1.5px solid ${accentColor}`,
                color: accentColor,
                fontSize: isLong ? 20 : 24,
                fontWeight: 800,
                letterSpacing: "0.14em",
                textTransform: "uppercase",
              }}
            >
              {scene.highlight_label}
            </div>
          ) : (
            <div />
          )}

          <div
            style={{
              padding: isLong ? "8px 22px" : "10px 24px",
              borderRadius: 12,
              backgroundColor: "rgba(250, 204, 21, 0.14)",
              border: `1.5px solid ${goldColor}`,
              color: goldColor,
              fontSize: isLong ? 22 : 26,
              fontWeight: 900,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
            }}
          >
            {currentPt.label}
          </div>
        </div>

        <div
          style={{
            fontSize: isLong ? 46 : 50,
            fontWeight: 900,
            color: "#F8FAFC",
            lineHeight: 1.12,
          }}
        >
          {scene.headline}
        </div>
        {scene.subtitle ? (
          <div style={{ fontSize: isLong ? 24 : 28, color: "#94A3B8", marginTop: 8 }}>
            {scene.subtitle}
          </div>
        ) : null}
      </div>

      {/* Central Giant Live Counter + Era Insight Card */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: isLong ? 20 : 28,
          margin: isLong ? "10px 0" : "18px 0",
        }}
      >
        <div
          style={{
            fontSize: isLong ? 142 : 138,
            fontWeight: 900,
            lineHeight: 1.0,
            color: isComplete ? goldColor : activeColor,
            textShadow: `0 0 48px ${(isComplete ? goldColor : activeColor)}66`,
            letterSpacing: "-0.03em",
            textAlign: "center",
            fontVariantNumeric: "tabular-nums",
          }}
        >
          {activeDisplay}
        </div>

        <div
          style={{
            backgroundColor: "rgba(15, 23, 42, 0.82)",
            border: `1.5px solid ${activeColor}66`,
            borderRadius: 18,
            padding: isLong ? "16px 34px" : "20px 28px",
            maxWidth: isLong ? 1100 : 920,
            textAlign: "center",
          }}
        >
          <div
            style={{
              fontSize: isLong ? 28 : 34,
              fontWeight: 800,
              color: "#F8FAFC",
            }}
          >
            {currentPt.label}
            {currentPt.display_value ? (
              <span style={{ color: activeColor }}> — {currentPt.display_value}</span>
            ) : null}
          </div>
          {currentPt.sublabel ? (
            <div
              style={{
                fontSize: isLong ? 22 : 27,
                color: "#CBD5E1",
                marginTop: 6,
                fontWeight: 500,
              }}
            >
              {currentPt.sublabel}
            </div>
          ) : null}
        </div>
      </div>

      {/* Signature Golden Progress Bar (0% -> 100%) */}
      <div
        style={{
          backgroundColor: "rgba(15, 23, 42, 0.86)",
          border: "1px solid rgba(250, 204, 21, 0.3)",
          borderRadius: 18,
          padding: isLong ? "18px 28px 22px" : "20px 24px 24px",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            marginBottom: 14,
          }}
        >
          <span
            style={{
              fontSize: isLong ? 19 : 22,
              fontWeight: 800,
              color: "#CBD5E1",
              letterSpacing: "0.1em",
              textTransform: "uppercase",
            }}
          >
            PROGRESSION ACROSS ERAS
          </span>
          <span
            style={{
              fontSize: isLong ? 26 : 30,
              fontWeight: 900,
              color: goldColor,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {(progress * 100).toFixed(1)}%
          </span>
        </div>

        {/* Golden Progress Track */}
        <div
          style={{
            position: "relative",
            width: "100%",
            height: isLong ? 20 : 24,
            borderRadius: 999,
            backgroundColor: "rgba(255,255,255,0.09)",
            overflow: "hidden",
            marginBottom: 18,
          }}
        >
          <div
            style={{
              width: `${Math.max(2, progress * 100)}%`,
              height: "100%",
              borderRadius: 999,
              background: "linear-gradient(90deg, #F59E0B, #FACC15)",
              boxShadow: "0 0 26px rgba(250, 204, 21, 0.65)",
            }}
          />
        </div>

        {/* Milestone Nodes */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            gap: 10,
          }}
        >
          {points.map((pt, idx) => {
            const threshold = points.length === 1 ? 0 : idx / (points.length - 1);
            const reached = progress >= threshold - 0.01;
            const dotColor = reached ? pt.color || goldColor : "#475569";
            return (
              <div
                key={`era-${idx}`}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems:
                    idx === 0
                      ? "flex-start"
                      : idx === points.length - 1
                        ? "flex-end"
                        : "center",
                  flex: 1,
                }}
              >
                <div
                  style={{
                    width: 12,
                    height: 12,
                    borderRadius: 999,
                    backgroundColor: dotColor,
                    boxShadow: reached ? `0 0 12px ${dotColor}` : "none",
                    marginBottom: 6,
                  }}
                />
                <span
                  style={{
                    fontSize: isLong ? 16 : 18,
                    fontWeight: reached ? 800 : 600,
                    color: reached ? "#F8FAFC" : "#64748B",
                    textAlign:
                      idx === 0
                        ? "left"
                        : idx === points.length - 1
                          ? "right"
                          : "center",
                  }}
                >
                  {pt.label}
                </span>
                {pt.display_value ? (
                  <span
                    style={{
                      fontSize: isLong ? 15 : 17,
                      fontWeight: 700,
                      color: reached ? dotColor : "#475569",
                    }}
                  >
                    {pt.display_value}
                  </span>
                ) : null}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
