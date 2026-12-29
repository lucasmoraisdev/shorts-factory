import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  secondaryColor: string;
  isLong: boolean;
}

const LOG_EPS = 1e-4;

export const ScaleRaceScene: React.FC<Props> = ({
  scene,
  accentColor,
  secondaryColor,
  isLong,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const points = scene.points.length > 0 ? scene.points : [{ label: "Baseline", value: 1 }];
  const logValues = points.map((p) => Math.log10(Math.max(Math.abs(p.value), LOG_EPS)));
  const minLog = Math.min(...logValues);
  const maxLog = Math.max(...logValues);
  const logSpan = Math.max(maxLog - minLog, 1);

  const headerSpring = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const rulerProgress = interpolate(
    frame,
    [12, Math.min(Math.max(48, scene.durationFrames * 0.55), scene.durationFrames - 10)],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  // Subtle continuous motion so long scenes stay visually alive
  const liveShimmer = interpolate(frame % 60, [0, 30, 60], [0.82, 1.0, 0.82]);

  const normalizedPos = (logVal: number): number => {
    if (points.length === 1) return 85;
    return 10 + ((logVal - minLog) / logSpan) * 84;
  };

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: isLong ? "96px 120px 156px" : "165px 54px 390px",
      }}
    >
      {/* Header */}
      <div
        style={{
          opacity: headerSpring,
          transform: `translateY(${interpolate(headerSpring, [0, 1], [22, 0])}px)`,
        }}
      >
        {scene.highlight_label ? (
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: isLong ? "7px 20px" : "9px 22px",
              borderRadius: 999,
              backgroundColor: `${secondaryColor}22`,
              border: `1.5px solid ${secondaryColor}`,
              color: secondaryColor,
              fontSize: isLong ? 20 : 24,
              fontWeight: 800,
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              marginBottom: isLong ? 14 : 18,
            }}
          >
            {scene.highlight_label}
          </div>
        ) : null}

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

      {/* Race Lanes */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: isLong ? 16 : 22,
          marginTop: isLong ? 20 : 28,
          marginBottom: isLong ? 20 : 28,
        }}
      >
        {points.map((pt, idx) => {
          const laneEnter = spring({
            frame: Math.max(0, frame - idx * 7),
            fps,
            config: { damping: 16, stiffness: 95 },
          });
          const raceFill = interpolate(
            frame,
            [6 + idx * 7, Math.min(scene.durationFrames - 12, 34 + idx * 10)],
            [0, 1],
            { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
          );

          const color = pt.color || (idx === 0 ? accentColor : secondaryColor);
          const targetPct = normalizedPos(logValues[idx]);
          const widthPct = Math.max(6, targetPct * raceFill);

          return (
            <div
              key={`${pt.label}-${idx}`}
              style={{
                opacity: laneEnter,
                transform: `translateX(${interpolate(laneEnter, [0, 1], [-24, 0])}px)`,
                backgroundColor: "rgba(15, 23, 42, 0.72)",
                border: `1.5px solid ${color}44`,
                borderRadius: 16,
                padding: isLong ? "14px 22px" : "18px 22px",
                display: "flex",
                flexDirection: "column",
                gap: isLong ? 10 : 12,
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 16,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 12, minWidth: 0 }}>
                  <div
                    style={{
                      width: isLong ? 14 : 16,
                      height: isLong ? 14 : 16,
                      borderRadius: 999,
                      backgroundColor: color,
                      boxShadow: `0 0 14px ${color}`,
                      flexShrink: 0,
                    }}
                  />
                  <span
                    style={{
                      fontSize: isLong ? 26 : 31,
                      fontWeight: 800,
                      color: "#F8FAFC",
                      whiteSpace: "nowrap",
                    }}
                  >
                    {pt.label}
                  </span>
                  {pt.series ? (
                    <span
                      style={{
                        padding: "3px 10px",
                        borderRadius: 6,
                        backgroundColor: `${color}22`,
                        color,
                        fontSize: isLong ? 16 : 19,
                        fontWeight: 800,
                        letterSpacing: "0.08em",
                        textTransform: "uppercase",
                      }}
                    >
                      {pt.series}
                    </span>
                  ) : null}
                  {pt.sublabel && isLong ? (
                    <span style={{ fontSize: 20, color: "#94A3B8", fontWeight: 500 }}>
                      — {pt.sublabel}
                    </span>
                  ) : null}
                </div>

                <span
                  style={{
                    fontSize: isLong ? 29 : 34,
                    fontWeight: 900,
                    color,
                    textShadow: `0 0 18px ${color}44`,
                    whiteSpace: "nowrap",
                  }}
                >
                  {pt.display_value || `${pt.value}${scene.unit || ""}`}
                </span>
              </div>

              {pt.sublabel && !isLong ? (
                <div style={{ fontSize: 22, color: "#94A3B8", marginTop: -4 }}>
                  {pt.sublabel}
                </div>
              ) : null}

              {/* Race Track Bar */}
              <div
                style={{
                  position: "relative",
                  width: "100%",
                  height: isLong ? 22 : 26,
                  borderRadius: 999,
                  backgroundColor: "rgba(255,255,255,0.07)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${widthPct}%`,
                    height: "100%",
                    borderRadius: 999,
                    background: `linear-gradient(90deg, ${color}88, ${color})`,
                    boxShadow: `0 0 22px ${color}88`,
                    opacity: liveShimmer,
                  }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Bottom Logarithmic Scale Ruler */}
      <div
        style={{
          backgroundColor: "rgba(15, 23, 42, 0.85)",
          border: "1px solid rgba(148, 163, 184, 0.25)",
          borderRadius: 16,
          padding: isLong ? "16px 26px 20px" : "18px 22px 22px",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: 12,
          }}
        >
          <span
            style={{
              fontSize: isLong ? 17 : 20,
              fontWeight: 800,
              color: "#94A3B8",
              letterSpacing: "0.14em",
              textTransform: "uppercase",
            }}
          >
            LOGARITHMIC ORDER-OF-MAGNITUDE SCALE
          </span>
          <span
            style={{
              fontSize: isLong ? 17 : 20,
              fontWeight: 700,
              color: secondaryColor,
            }}
          >
            {Math.max(1, Math.round(logSpan))} ORDERS OF MAGNITUDE
          </span>
        </div>

        <div style={{ position: "relative", height: isLong ? 44 : 52 }}>
          {/* Base rail */}
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: 14,
              height: 4,
              borderRadius: 999,
              backgroundColor: "rgba(255,255,255,0.14)",
            }}
          />
          {/* Animated rail sweep */}
          <div
            style={{
              position: "absolute",
              left: 0,
              width: `${rulerProgress * 100}%`,
              top: 14,
              height: 4,
              borderRadius: 999,
              background: `linear-gradient(90deg, ${accentColor}, ${secondaryColor})`,
            }}
          />

          {/* Pins along log ruler */}
          {points.map((pt, idx) => {
            const posPct = normalizedPos(logValues[idx]);
            const visible = rulerProgress >= posPct / 110;
            const color = pt.color || accentColor;
            return (
              <div
                key={`pin-${idx}`}
                style={{
                  position: "absolute",
                  left: `${posPct}%`,
                  top: 5,
                  transform: "translateX(-50%)",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  opacity: visible ? 1 : 0.25,
                }}
              >
                <div
                  style={{
                    width: isLong ? 20 : 22,
                    height: isLong ? 20 : 22,
                    borderRadius: 999,
                    backgroundColor: color,
                    border: "3px solid #090D16",
                    boxShadow: `0 0 16px ${color}`,
                  }}
                />
                <span
                  style={{
                    marginTop: 4,
                    fontSize: isLong ? 15 : 17,
                    fontWeight: 800,
                    color,
                    whiteSpace: "nowrap",
                  }}
                >
                  {pt.display_value || pt.label}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
