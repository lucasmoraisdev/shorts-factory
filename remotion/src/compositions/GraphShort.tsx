import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { BackgroundGrid } from "../components/BackgroundGrid";
import { BarChartScene } from "../components/BarChartScene";
import { ChapterTitleScene } from "../components/ChapterTitleScene";
import { DualLineRevealScene } from "../components/DualLineRevealScene";
import { HookCounterScene } from "../components/HookCounterScene";
import { KineticCaptions } from "../components/KineticCaptions";
import { LineChartRevealScene } from "../components/LineChartRevealScene";
import { ProgressEraCounterScene } from "../components/ProgressEraCounterScene";
import { ScaleRaceScene } from "../components/ScaleRaceScene";
import { SplitComparisonScene } from "../components/SplitComparisonScene";
import { StatGridScene } from "../components/StatGridScene";
import { TimelineMilestonesScene } from "../components/TimelineMilestonesScene";
import { GraphShortProps } from "../types";

export const GraphShort: React.FC<GraphShortProps> = (props) => {
  const isLong = props.format === "long";

  return (
    <AbsoluteFill
      style={{
        fontFamily: props.fontFamily || "'Bahnschrift', 'Segoe UI', 'Arial', system-ui, sans-serif",
      }}
    >
      <BackgroundGrid
        bgColor={props.bgColor}
        accentColor={props.accentColor}
        channelName={props.channelName}
        sourceNote={props.sourceNote}
        isLong={isLong}
      />

      {props.audioSrc ? <Audio src={staticFile(props.audioSrc)} /> : null}

      {props.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={Math.max(15, scene.durationFrames)}
        >
          {scene.visual_type === "hook_counter" ? (
            <HookCounterScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "bar_chart" ? (
            <BarChartScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "line_reveal" ? (
            <LineChartRevealScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "chapter_title" ? (
            <ChapterTitleScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "dual_line_reveal" ? (
            <DualLineRevealScene
              scene={scene}
              accentColor={props.accentColor}
              secondaryColor={props.secondaryColor}
              isLong={isLong}
            />
          ) : scene.visual_type === "timeline_milestones" ? (
            <TimelineMilestonesScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "stat_grid" ? (
            <StatGridScene scene={scene} accentColor={props.accentColor} isLong={isLong} />
          ) : scene.visual_type === "scale_race" ? (
            <ScaleRaceScene
              scene={scene}
              accentColor={props.accentColor}
              secondaryColor={props.secondaryColor}
              isLong={isLong}
            />
          ) : scene.visual_type === "progress_era_counter" ? (
            <ProgressEraCounterScene
              scene={scene}
              accentColor={props.accentColor}
              secondaryColor={props.secondaryColor}
              isLong={isLong}
            />
          ) : (
            <SplitComparisonScene
              scene={scene}
              accentColor={props.accentColor}
              secondaryColor={props.secondaryColor}
              isLong={isLong}
            />
          )}
        </Sequence>
      ))}

      <KineticCaptions
        words={props.words}
        highlightColor={props.captionHighlight}
        isLong={isLong}
      />
    </AbsoluteFill>
  );
};
