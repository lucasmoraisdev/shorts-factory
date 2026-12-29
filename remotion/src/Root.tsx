import React from "react";
import { Composition } from "remotion";
import { CartoonInfra } from "./compositions/CartoonInfra";
import { GraphShort } from "./compositions/GraphShort";
import { CartoonInfraProps, GraphShortProps } from "./types";

const defaultProps: GraphShortProps = {
  format: "short",
  fps: 30,
  totalFrames: 300,
  channelName: "Data Pulse Demo",
  sourceNote: "Source: World Bank / FRED",
  accentColor: "#10B981",
  secondaryColor: "#F59E0B",
  dangerColor: "#EF4444",
  bgColor: "#090D16",
  captionHighlight: "#FACC15",
  scenes: [
    {
      id: "s1",
      visual_type: "hook_counter",
      headline: "The Hidden Purchasing Power Crash",
      subtitle: "US Dollar real value since 1971",
      unit: "%",
      highlight_label: "LOST VALUE",
      points: [{ label: "Lost", value: 87, display_value: "-87%", color: "#EF4444" }],
      startFrame: 0,
      durationFrames: 150,
    },
    {
      id: "s2",
      visual_type: "bar_chart",
      headline: "Median Home vs Median Income",
      subtitle: "Price-to-income ratio shift",
      unit: "x",
      points: [
        { label: "1970", value: 2.4, display_value: "2.4x", color: "#10B981" },
        { label: "1990", value: 3.1, display_value: "3.1x", color: "#38BDF8" },
        { label: "2010", value: 4.2, display_value: "4.2x", color: "#F59E0B" },
        { label: "2025", value: 5.8, display_value: "5.8x", color: "#EF4444" },
      ],
      startFrame: 150,
      durationFrames: 150,
    },
  ],
  words: [],
};

const defaultCartoonProps: CartoonInfraProps = {
  format: "short",
  fps: 30,
  totalFrames: 300,
  channelName: "Cartoon Explainer Demo",
  accentColor: "#E11D48",
  secondaryColor: "#FACC15",
  captionHighlight: "#FACC15",
  scenes: [
    {
      id: "s1",
      badge_label: "BRIDGE PIER PARADOX",
      animation_preset: "bridge_paradox",
      startFrame: 0,
      durationFrames: 150,
    },
    {
      id: "s2",
      badge_label: "STEP 1: COFFERDAM",
      animation_preset: "cofferdam_barge",
      startFrame: 150,
      durationFrames: 150,
    },
  ],
  words: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="GraphShort"
        component={GraphShort}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultProps}
        calculateMetadata={({ props }) => {
          const isLong = props.format === "long";
          return {
            width: isLong ? 1920 : 1080,
            height: isLong ? 1080 : 1920,
            fps: props.fps || 30,
            durationInFrames: Math.max(60, props.totalFrames || 300),
          };
        }}
      />
      <Composition
        id="CartoonInfra"
        component={CartoonInfra}
        durationInFrames={300}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultCartoonProps}
        calculateMetadata={({ props }) => {
          const isLong = props.format === "long";
          return {
            width: isLong ? 1920 : 1080,
            height: isLong ? 1080 : 1920,
            fps: props.fps || 30,
            durationInFrames: Math.max(60, props.totalFrames || 300),
          };
        }}
      />
    </>
  );
};
