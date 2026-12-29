export interface GraphPoint {
  label: string;
  value: number;
  display_value?: string | null;
  sublabel?: string;
  color?: string | null;
  series?: string;
}

export interface TimedGraphScene {
  id: string;
  visual_type:
    | "hook_counter"
    | "bar_chart"
    | "line_reveal"
    | "split_vs"
    | "chapter_title"
    | "dual_line_reveal"
    | "timeline_milestones"
    | "stat_grid"
    | "scale_race"
    | "progress_era_counter";
  headline: string;
  subtitle?: string;
  unit?: string;
  highlight_label?: string;
  points: GraphPoint[];
  startFrame: number;
  durationFrames: number;
}

export interface WordTiming {
  word: string;
  start: number;
  end: number;
}

export type GraphShortProps = {
  format: "short" | "long";
  fps: number;
  totalFrames: number;
  channelName: string;
  sourceNote?: string;
  accentColor: string;
  secondaryColor: string;
  dangerColor: string;
  bgColor: string;
  captionHighlight: string;
  fontFamily?: string;
  audioSrc?: string;
  scenes: TimedGraphScene[];
  words: WordTiming[];
};

export interface TimedCartoonScene {
  id: string;
  badge_label: string;
  animation_preset: string;
  startFrame: number;
  durationFrames: number;
}

export type CartoonInfraProps = {
  format: "short" | "long";
  fps: number;
  totalFrames: number;
  channelName: string;
  accentColor: string;
  secondaryColor: string;
  captionHighlight: string;
  fontFamily?: string;
  audioSrc?: string;
  scenes: TimedCartoonScene[];
  words: WordTiming[];
};
