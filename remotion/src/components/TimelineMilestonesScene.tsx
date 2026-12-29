import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TimedGraphScene } from "../types";

interface Props {
  scene: TimedGraphScene;
  accentColor: string;
  isLong: boolean;
}

export const TimelineMilestonesScene: React.FC<Props> = ({ scene, accentColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pts = scene.points;
  const titleSpring = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const trackProgress = interpolate(frame, [6, Math.max(30, scene.durationFrames - 30)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: isLong ? "70px 110px 130px" : "160px 56px 380px",
      }}
    >
      <div
        style={{
          opacity: titleSpring,
          transform: `translateY(${interpolate(titleSpring, [0, 1], [20, 0])}px)`,
          marginBottom: isLong ? 46 : 40,
          textAlign: "center",
        }}
      >
        <div style={{ fontSize: isLong ? 48 : 50, fontWeight: 900, color: "#F8FAFC", lineHeight: 1.12 }}>
          {scene.headline}
        </div>
        {scene.subtitle ? (
          <div style={{ fontSize: isLong ? 26 : 28, color: "#94A3B8", marginTop: 10 }}>
            {scene.subtitle}
          </div>
        ) : null}
      </div>

      {/* Horizontal glowing track + staggered milestone cards */}
      <div style={{ position: "relative", width: "100%", padding: isLong ? "160px 0" : "40px 0" }}>
        {/* Background rail */}
        <div
          style={{
            position: "absolute",
            top: "50%",
            left: 40,
            right: 40,
            height: 6,
            backgroundColor: "rgba(255,255,255,0.1)",
            borderRadius: 999,
            transform: "translateY(-50%)",
          }}
        />
        {/* Active animated rail */}
        <div
          style={{
            position: "absolute",
            top: "50%",
            left: 40,
            width: `calc((100% - 80px) * ${trackProgress})`,
            height: 6,
            background: `linear-gradient(90deg, #38BDF8, ${accentColor}, #FACC15)`,
            borderRadius: 999,
            transform: "translateY(-50%)",
            boxShadow: `0 0 20px ${accentColor}77`,
          }}
        />

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            position: "relative",
            zIndex: 2,
            padding: "0 20px",
          }}
        >
          {pts.map((pt, idx) => {
            const delay = Math.round((idx / Math.max(1, pts.length)) * Math.min(90, scene.durationFrames * 0.45));
            const cardSpring = spring({
              frame: Math.max(0, frame - delay),
              fps,
              config: { damping: 14, stiffness: 110 },
            });
            const color = pt.color || accentColor;
            const isTop = idx % 2 === 0;

            return (
              <div
                key={`${pt.label}-${idx}`}
                style={{
                  position: "relative",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  flex: 1,
                }}
              >
                {/* Milestone card alternating above / below the rail */}
                <div
                  style={{
                    position: "absolute",
                    bottom: isTop ? 42 : undefined,
                    top: isTop ? undefined : 42,
                    width: isLong ? Math.min(300, Math.floor(1500 / Math.max(pts.length, 3))) : 240,
                    padding: "18px 20px",
                    borderRadius: 20,
                    backgroundColor: "rgba(15, 23, 42, 0.9)",
                    border: `2px solid ${color}`,
                    boxShadow: `0 0 28px ${color}33`,
                    textAlign: "center",
                    opacity: cardSpring,
                    transform: `translateY(${interpolate(cardSpring, [0, 1], [isTop ? 24 : -24, 0])}px) scale(${interpolate(
                      cardSpring,
                      [0, 1],
                      [0.92, 1]
                    )})`,
                  }}
                >
                  <div
                    style={{
                      fontSize: isLong ? 24 : 26,
                      fontWeight: 900,
                      color,
                      letterSpacing: "0.08em",
                    }}
                  >
                    {pt.label}
                  </div>
                  <div
                    style={{
                      fontSize: isLong ? 24 : 26,
                      fontWeight: 800,
                      color: "#F8FAFC",
                      marginTop: 6,
                      lineHeight: 1.2,
                    }}
                  >
                    {pt.display_value || `${pt.value}`}
                  </div>
                  {pt.sublabel ? (
                    <div
                      style={{
                        fontSize: isLong ? 19 : 21,
                        color: "#94A3B8",
                        marginTop: 6,
                        lineHeight: 1.25,
                      }}
                    >
                      {pt.sublabel}
                    </div>
                  ) : null}
                </div>

                {/* Vertical connector tick */}
                <div
                  style={{
                    position: "absolute",
                    bottom: isTop ? 12 : undefined,
                    top: isTop ? undefined : 12,
                    width: 3,
                    height: 30,
                    backgroundColor: color,
                    opacity: cardSpring,
                  }}
                />

                {/* Center glowing node */}
                <div
                  style={{
                    width: 26,
                    height: 26,
                    borderRadius: "50%",
                    backgroundColor: "#090D16",
                    border: `5px solid ${color}`,
                    boxShadow: `0 0 20px ${color}`,
                    transform: `scale(${cardSpring})`,
                  }}
                />
              </div>
            );
          })}
        </div>
      </div>

      {scene.highlight_label ? (
        <div
          style={{
            marginTop: 42,
            textAlign: "center",
            fontSize: isLong ? 27 : 30,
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
