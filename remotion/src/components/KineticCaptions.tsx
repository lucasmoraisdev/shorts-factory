import React, { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { WordTiming } from "../types";

interface Props {
  words: WordTiming[];
  highlightColor: string;
  isLong: boolean;
}

const ABBREV_ENDINGS = new Set([
  "mr.",
  "mrs.",
  "ms.",
  "dr.",
  "st.",
  "vs.",
  "u.s.",
  "u.k.",
  "u.s.a.",
]);

const isSentenceEnd = (word: string): boolean => {
  const cleaned = word.trim().replace(/["'”’)]+$/, "");
  if (!cleaned) return false;
  if (ABBREV_ENDINGS.has(cleaned.toLowerCase())) return false;
  return cleaned.endsWith(".") || cleaned.endsWith("!") || cleaned.endsWith("?");
};

/**
 * Groups timed words into balanced display chunks that NEVER cross a sentence
 * boundary (`.`, `!`, `?`) or a clear speech pause (>= 0.45s).
 */
export const buildCaptionChunks = (
  words: WordTiming[],
  maxChunkSize: number,
  pauseGapSec = 0.45
): WordTiming[][] => {
  if (!words.length) return [];

  const utterances: WordTiming[][] = [];
  let current: WordTiming[] = [];

  for (const w of words) {
    if (current.length > 0 && w.start - current[current.length - 1].end >= pauseGapSec) {
      utterances.push(current);
      current = [];
    }
    current.push(w);
    if (isSentenceEnd(w.word)) {
      utterances.push(current);
      current = [];
    }
  }
  if (current.length > 0) {
    utterances.push(current);
  }

  const chunks: WordTiming[][] = [];
  for (const utt of utterances) {
    const n = utt.length;
    if (n <= maxChunkSize) {
      chunks.push(utt);
      continue;
    }
    const numChunks = Math.ceil(n / maxChunkSize);
    const base = Math.floor(n / numChunks);
    const rem = n % numChunks;
    let cursor = 0;
    for (let c = 0; c < numChunks; c++) {
      const size = base + (c < rem ? 1 : 0);
      chunks.push(utt.slice(cursor, cursor + size));
      cursor += size;
    }
  }
  return chunks;
};

export const KineticCaptions: React.FC<Props> = ({ words, highlightColor, isLong }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const now = frame / fps;

  const chunkSize = isLong ? 5 : 3;
  const chunks = useMemo(() => buildCaptionChunks(words, chunkSize), [words, chunkSize]);

  if (!chunks.length) return null;

  let activeChunk: WordTiming[] | null = null;
  let activeWordIndex = -1;

  for (let i = 0; i < chunks.length; i++) {
    const chunk = chunks[i];
    const chunkStart = chunk[0].start;
    const rawEnd = chunk[chunk.length - 1].end + 0.15;
    const nextStart = i + 1 < chunks.length ? chunks[i + 1][0].start : null;
    const chunkEnd = nextStart !== null ? Math.min(rawEnd, Math.max(chunk[chunk.length - 1].end, nextStart - 0.02)) : rawEnd;

    if (now >= chunkStart - 0.03 && now <= chunkEnd) {
      activeChunk = chunk;
      activeWordIndex = chunk.findIndex((w) => now >= w.start - 0.03 && now <= w.end + 0.08);
      if (activeWordIndex === -1) {
        activeWordIndex = chunk.reduce((best, w, idx) => (now >= w.start ? idx : best), 0);
      }
      break;
    }
  }

  if (!activeChunk) return null;

  return (
    <div
      style={{
        position: "absolute",
        bottom: isLong ? 74 : 250,
        left: 56,
        right: 56,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: isLong ? 14 : 16,
          padding: isLong ? "14px 28px" : "18px 30px",
          borderRadius: 20,
          backgroundColor: "rgba(5, 8, 16, 0.76)",
          border: "1px solid rgba(255,255,255,0.12)",
        }}
      >
        {activeChunk.map((w, idx) => {
          const isCurrent = idx === activeWordIndex;
          return (
            <span
              key={`${w.word}-${idx}`}
              style={{
                fontSize: isLong ? 42 : 58,
                fontWeight: 900,
                textTransform: "uppercase",
                letterSpacing: "0.02em",
                color: isCurrent ? highlightColor : "#FFFFFF",
                transform: isCurrent ? "scale(1.08)" : "scale(1)",
                textShadow: "0 4px 14px rgba(0,0,0,0.95)",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
