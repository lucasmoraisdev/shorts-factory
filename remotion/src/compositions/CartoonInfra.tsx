import React from "react";
import { AbsoluteFill, Audio, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import {
  BedrockPilesScene,
  BridgeParadoxScene,
  CofferdamBargeScene,
  DewateringPitScene,
  FinalBridgeScene,
  InterlockingSteelScene,
} from "../components/cartoon/BridgeScenes";
import { RetroCaptions } from "../components/cartoon/CartoonActors";
import { CartoonInfraProps, TimedCartoonScene } from "../types";

const SceneRenderer: React.FC<{ scene: TimedCartoonScene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  // Classic Pica-Pau cartoon circular Iris Wipe entrance on every scene cut!
  const irisRadius = interpolate(frame, [0, 12], [0, 145], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  let content: React.ReactNode;
  switch (scene.animation_preset) {
    case "bridge_paradox":
      content = <BridgeParadoxScene durationFrames={scene.durationFrames} />;
      break;
    case "cofferdam_barge":
      content = <CofferdamBargeScene durationFrames={scene.durationFrames} />;
      break;
    case "interlocking_steel":
      content = <InterlockingSteelScene durationFrames={scene.durationFrames} />;
      break;
    case "dewatering_pit":
      content = <DewateringPitScene durationFrames={scene.durationFrames} />;
      break;
    case "bedrock_piles":
      content = <BedrockPilesScene durationFrames={scene.durationFrames} />;
      break;
    case "final_bridge":
    default:
      content = <FinalBridgeScene durationFrames={scene.durationFrames} />;
      break;
  }

  return (
    <AbsoluteFill
      style={{
        clipPath: frame < 12 ? `circle(${irisRadius}% at 50% 50%)` : undefined,
      }}
    >
      {content}
    </AbsoluteFill>
  );
};

export const CartoonInfra: React.FC<CartoonInfraProps> = (props) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const isLong = props.format === "long";
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

  // Active scene badge label
  const activeScene =
    props.scenes.find((s) => frame >= s.startFrame && frame < s.startFrame + s.durationFrames) ||
    props.scenes[props.scenes.length - 1];

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#141824",
        fontFamily: props.fontFamily || "'Trebuchet MS', 'Segoe UI', 'Arial Black', sans-serif",
      }}
    >
      {props.audioSrc ? <Audio src={staticFile(props.audioSrc)} /> : null}

      {props.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={Math.max(15, scene.durationFrames)}
        >
          <SceneRenderer scene={scene} />
        </Sequence>
      ))}

      {/* Top Cartoon Progress Ribbon */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 10,
          backgroundColor: "rgba(20, 24, 36, 0.35)",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${progress * 100}%`,
            backgroundColor: "#FACC15",
            borderRight: "4px solid #141824",
          }}
        />
      </div>

      {/* Retro Cartoon Channel Badge + Scene Step Pill */}
      <div
        style={{
          position: "absolute",
          top: isLong ? 34 : 84,
          left: 48,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          gap: 14,
        }}
      >
        <div
          style={{
            padding: "10px 24px",
            borderRadius: 999,
            backgroundColor: "#FFFDF5",
            border: "5px solid #141824",
            boxShadow: "5px 6px 0 #141824",
            display: "flex",
            alignItems: "center",
            gap: 12,
          }}
        >
          <div
            style={{
              width: 14,
              height: 14,
              borderRadius: 999,
              backgroundColor: "#E11D48",
              border: "3px solid #141824",
            }}
          />
          <span
            style={{
              color: "#141824",
              fontSize: isLong ? 22 : 26,
              fontWeight: 900,
              letterSpacing: "0.06em",
              textTransform: "uppercase",
            }}
          >
            {props.channelName}
          </span>
        </div>

        {activeScene?.badge_label ? (
          <div
            style={{
              padding: "10px 24px",
              borderRadius: 16,
              backgroundColor: "#FACC15",
              border: "5px solid #141824",
              boxShadow: "5px 6px 0 #141824",
              color: "#141824",
              fontSize: isLong ? 26 : 32,
              fontWeight: 900,
              letterSpacing: "0.04em",
              textTransform: "uppercase",
            }}
          >
            {activeScene.badge_label}
          </div>
        ) : null}
      </div>

      <RetroCaptions
        words={props.words}
        highlightColor={props.captionHighlight}
        isLong={isLong}
      />
    </AbsoluteFill>
  );
};
