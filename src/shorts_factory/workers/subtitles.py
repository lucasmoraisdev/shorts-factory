from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import soundfile as sf

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.schemas.episode import VideoFormat, WordTimestamp

_ABBREV_ENDINGS = frozenset({"mr.", "mrs.", "ms.", "dr.", "st.", "vs.", "u.s.", "u.k.", "u.s.a."})


def _is_sentence_end(word: str) -> bool:
    cleaned = word.strip().rstrip("\"'”’)")
    if not cleaned:
        return False
    if cleaned.lower() in _ABBREV_ENDINGS:
        return False
    return cleaned.endswith((".", "!", "?"))


def merge_split_tokens(words: list[WordTimestamp]) -> list[WordTimestamp]:
    """Re-joins Whisper sub-word splits (decimals, %, hyphens, contractions) into single visual tokens."""
    if not words:
        return []

    # Step 1: Attach standalone leading currency prefixes (e.g. "$" + "59.99") to the following token.
    pre_merged: list[WordTimestamp] = []
    i = 0
    while i < len(words):
        curr = words[i]
        if curr.word in ("$", "€", "£") and i + 1 < len(words):
            nxt = words[i + 1]
            pre_merged.append(
                WordTimestamp(
                    word=f"{curr.word}{nxt.word}",
                    start=curr.start,
                    end=nxt.end,
                )
            )
            i += 2
        else:
            pre_merged.append(curr)
            i += 1

    # Step 2: Merge decimal continuations (.99, .6), percent signs (%), hyphen suffixes (-time, -player),
    # contractions ('s, n't), and standalone punctuation onto the preceding token.
    merged: list[WordTimestamp] = []
    for curr in pre_merged:
        tok = curr.word
        should_attach = False
        if merged:
            prev_word = merged[-1].word
            if re.match(r"^\.\d", tok):
                should_attach = True
            elif re.match(r"^%[.,!?;:]*$", tok):
                should_attach = True
            elif tok.startswith("-") and len(tok) > 1 and not tok.startswith("--"):
                should_attach = True
            elif prev_word.endswith("-") and not prev_word.endswith("--"):
                should_attach = True
            elif re.match(r"^[.,!?;:]+$", tok):
                should_attach = True
            elif re.match(r"^['’](?:s|t|re|ve|ll|d|m)[.,!?;:]*$", tok, re.IGNORECASE) or tok.lower().startswith("n't"):
                should_attach = True

        if should_attach:
            prev = merged[-1]
            merged[-1] = WordTimestamp(
                word=f"{prev.word}{tok}",
                start=prev.start,
                end=max(prev.end, curr.end),
            )
        else:
            merged.append(curr)

    # Step 3: Clean redundant double percent in ranges ("30% to 45%" -> "30 to 45%").
    for idx in range(len(merged) - 2):
        w0 = merged[idx].word
        w1 = merged[idx + 1].word.lower()
        w2 = merged[idx + 2].word
        if (
            re.match(r"^\d+(?:\.\d+)?%$", w0)
            and w1 == "to"
            and re.match(r"^\d+(?:\.\d+)?%[.,!?;:]*$", w2)
        ):
            merged[idx] = WordTimestamp(
                word=w0[:-1],
                start=merged[idx].start,
                end=merged[idx].end,
            )

    return merged


def group_caption_chunks(
    words: list[WordTimestamp],
    max_words: int = 5,
    pause_gap_sec: float = 0.45,
) -> list[list[WordTimestamp]]:
    """Groups caption words so every new sentence or long pause always begins on a fresh line."""
    if not words:
        return []

    utterances: list[list[WordTimestamp]] = []
    current: list[WordTimestamp] = []
    for w in words:
        if current and (w.start - current[-1].end) >= pause_gap_sec:
            utterances.append(current)
            current = []
        current.append(w)
        if _is_sentence_end(w.word):
            utterances.append(current)
            current = []
    if current:
        utterances.append(current)

    chunks: list[list[WordTimestamp]] = []
    for utt in utterances:
        n = len(utt)
        if n <= max_words:
            chunks.append(utt)
            continue
        num_chunks = math.ceil(n / max_words)
        base = n // num_chunks
        rem = n % num_chunks
        cursor = 0
        for c_idx in range(num_chunks):
            size = base + (1 if c_idx < rem else 0)
            chunks.append(utt[cursor : cursor + size])
            cursor += size
    return chunks


def _format_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        secs += 1
        cs = 0
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def _hex_to_ass_bgr(color: str) -> str:
    c = color.strip()
    if c.startswith("&H"):
        return c
    c = c.lstrip("#")
    if len(c) != 6:
        return "&H0000FFFF&"
    r, g, b = c[0:2], c[2:4], c[4:6]
    return f"&H00{b}{g}{r}&".upper()


class SubtitleWorker:
    """Extracts word-level timestamps with Faster-Whisper and builds viral .ASS + JSON captions."""

    def __init__(self, profile: ProfileConfig) -> None:
        self.profile = profile
        self._model = None

    def _load_model(self, force_cpu: bool = False):
        from faster_whisper import WhisperModel

        device = "cpu" if force_cpu else self.profile.subtitles.device
        compute_type = "int8" if force_cpu else self.profile.subtitles.compute_type
        if device == "auto":
            try:
                import ctranslate2

                device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                device = "cpu"
        if device == "cpu" and compute_type == "float16":
            compute_type = "int8"

        try:
            return WhisperModel(
                self.profile.subtitles.model_size,
                device=device,
                compute_type=compute_type,
            )
        except Exception:
            return WhisperModel(
                self.profile.subtitles.model_size,
                device="cpu",
                compute_type="int8",
            )

    def _get_model(self):
        if self._model is None:
            self._model = self._load_model(force_cpu=False)
        return self._model

    def transcribe_words(self, audio_path: Path, language: str = "en") -> list[WordTimestamp]:
        lang_code = language.split("-")[0].lower()

        # Load and resample WAV to 16kHz mono float32 directly via soundfile/numpy
        # so faster-whisper bypasses PyAV version incompatibilities.
        audio, sr = sf.read(audio_path, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != 16000:
            new_len = int(round(len(audio) * 16000 / sr))
            audio = np.interp(
                np.linspace(0, len(audio) - 1, new_len),
                np.arange(len(audio)),
                audio,
            ).astype(np.float32)

        def _run(model) -> list[WordTimestamp]:
            segments, _info = model.transcribe(
                audio,
                language=lang_code,
                word_timestamps=True,
                vad_filter=True,
            )
            result: list[WordTimestamp] = []
            for seg in segments:
                if not seg.words:
                    continue
                for w in seg.words:
                    token = w.word.strip()
                    if not token:
                        continue
                    result.append(
                        WordTimestamp(
                            word=token,
                            start=round(float(w.start), 3),
                            end=round(float(w.end), 3),
                        )
                    )
            return merge_split_tokens(result)

        try:
            return _run(self._get_model())
        except RuntimeError as exc:
            if any(k in str(exc).lower() for k in ("cublas", "cudnn", "cuda")):
                self._model = self._load_model(force_cpu=True)
                return _run(self._model)
            raise

    @staticmethod
    def write_ass_captions(
        words: list[WordTimestamp],
        out_ass: Path,
        channel: ChannelConfig,
        video_format: VideoFormat = "short",
        words_per_group: int = 3,
    ) -> Path:
        play_x, play_y = (1080, 1920) if video_format == "short" else (1920, 1080)
        font_size = 76 if video_format == "short" else 64
        margin_v = 360 if video_format == "short" else 90
        highlight = _hex_to_ass_bgr(channel.visual.caption_highlight)

        header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_x}
PlayResY: {play_y}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Viral,Arial Black,{font_size},&H00FFFFFF&,{highlight},&H00000000&,&H80000000&,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        events: list[str] = []
        chunks = group_caption_chunks(words, max_words=words_per_group)
        for group in chunks:
            if not group:
                continue
            for active_idx, active_word in enumerate(group):
                start = active_word.start
                end = (
                    group[active_idx + 1].start
                    if active_idx + 1 < len(group)
                    else max(active_word.end, active_word.start + 0.15)
                )
                parts: list[str] = []
                for idx, w in enumerate(group):
                    escaped = _escape_ass(w.word.upper())
                    if idx == active_idx:
                        parts.append(f"{{\\c{highlight}\\fscx108\\fscy108}}{escaped}{{\\r}}")
                    else:
                        parts.append(escaped)
                line = " ".join(parts)
                events.append(
                    f"Dialogue: 0,{_format_ass_time(start)},{_format_ass_time(end)},Viral,,0,0,0,,{line}"
                )

        out_ass.parent.mkdir(parents=True, exist_ok=True)
        out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
        return out_ass

    @staticmethod
    def save_words_json(words: list[WordTimestamp], out_json: Path) -> Path:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(
            json.dumps([w.model_dump() for w in words], indent=2),
            encoding="utf-8",
        )
        return out_json
