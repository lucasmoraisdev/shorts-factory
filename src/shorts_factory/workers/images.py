from __future__ import annotations

import copy
import json
import os
import textwrap
import time
import uuid
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont

from shorts_factory.config import ChannelConfig, ProfileConfig
from shorts_factory.schemas.episode import VideoFormat, VisualScene


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return (56, 189, 248)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def render_schematic_placeholder(
    scene: VisualScene,
    channel: ChannelConfig,
    out_path: Path,
    video_format: VideoFormat = "short",
) -> Path:
    """Renders a clean blueprint-style engineering fallback visual when no image file is supplied."""
    w, h = (1080, 1920) if video_format == "short" else (1920, 1080)
    bg = _hex_to_rgb(channel.visual.bg_color)
    accent = _hex_to_rgb(channel.visual.accent_color)
    secondary = _hex_to_rgb(channel.visual.secondary_color)

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Blueprint grid
    step = 64
    grid_color = (bg[0] + 16, bg[1] + 22, bg[2] + 34)
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=grid_color, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=grid_color, width=1)

    # Central technical diagram frame
    cx, cy = w // 2, int(h * 0.44)
    radius = 250 if video_format == "short" else 220
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=accent, width=5)
    draw.ellipse([cx - radius + 36, cy - radius + 36, cx + radius - 36, cy + radius - 36], outline=secondary, width=2)
    draw.line([(cx - radius - 80, cy), (cx + radius + 80, cy)], fill=accent, width=2)
    draw.line([(cx, cy - radius - 80), (cx, cy + radius + 80)], fill=accent, width=2)

    title_font = _load_font(48 if video_format == "short" else 44, bold=True)
    body_font = _load_font(30 if video_format == "short" else 28, bold=False)

    label = (scene.badge_label or scene.id).upper()
    draw.text((80, int(h * 0.14)), f"// {label}", fill=accent, font=title_font)

    wrapped = textwrap.wrap(scene.image_prompt[:180], width=36 if video_format == "short" else 64)
    y_text = cy + radius + 55
    for line in wrapped[:4]:
        draw.text((80, y_text), line, fill=(203, 213, 225), font=body_font)
        y_text += 42

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path


class ImageWorker:
    """Pluggable visual asset worker: folder_manual | comfyui_flux (local GPU) | fal_flux | placeholder."""

    def __init__(self, profile: ProfileConfig, repo_root: Path) -> None:
        self.profile = profile
        self.repo_root = repo_root

    def _find_manual_asset(self, scene: VisualScene, channel_slug: str, episode_id: str) -> Path | None:
        if scene.asset_file:
            p = Path(scene.asset_file)
            if not p.is_absolute():
                p = self.repo_root / p
            if p.exists():
                return p
        assets_dir = self.repo_root / "channels" / channel_slug / "assets" / episode_id
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = assets_dir / f"{scene.id}{ext}"
            if candidate.exists():
                return candidate
        return None

    def _generate_comfyui(
        self,
        prompt: str,
        out_path: Path,
        video_format: VideoFormat,
    ) -> Path:
        base_url = self.profile.images.comfyui_url.rstrip("/")
        wf_path = self.repo_root / self.profile.images.comfyui_workflow
        if not wf_path.exists():
            raise FileNotFoundError(f"ComfyUI workflow template not found: {wf_path}")
        workflow = copy.deepcopy(json.loads(wf_path.read_text(encoding="utf-8")))

        # Inject prompt, seed, and resolution placeholders
        w, h = (768, 1344) if video_format == "short" else (1344, 768)
        seed = int(uuid.uuid4().int % (2**31))
        for node in workflow.values():
            inputs = node.get("inputs", {})
            if node.get("class_type") in ("CLIPTextEncode", "CLIPTextEncodeFlux") and "text" in inputs:
                if inputs["text"] == "__PROMPT__":
                    inputs["text"] = prompt
            if node.get("class_type") in ("EmptySD3LatentImage", "EmptyLatentImage"):
                inputs["width"] = w
                inputs["height"] = h
            if "seed" in inputs and inputs["seed"] == 0:
                inputs["seed"] = seed
            if "noise_seed" in inputs and inputs["noise_seed"] == 0:
                inputs["noise_seed"] = seed

        client_id = str(uuid.uuid4())
        with httpx.Client(timeout=300.0) as client:
            resp = client.post(f"{base_url}/prompt", json={"prompt": workflow, "client_id": client_id})
            resp.raise_for_status()
            prompt_id = resp.json()["prompt_id"]

            for _ in range(180):
                hist = client.get(f"{base_url}/history/{prompt_id}").json()
                if prompt_id in hist:
                    outputs = hist[prompt_id].get("outputs", {})
                    for out_node in outputs.values():
                        imgs = out_node.get("images", [])
                        if imgs:
                            img_meta = imgs[0]
                            img_resp = client.get(
                                f"{base_url}/view",
                                params={
                                    "filename": img_meta["filename"],
                                    "subfolder": img_meta.get("subfolder", ""),
                                    "type": img_meta.get("type", "output"),
                                },
                            )
                            img_resp.raise_for_status()
                            out_path.parent.mkdir(parents=True, exist_ok=True)
                            out_path.write_bytes(img_resp.content)
                            return out_path
                time.sleep(1.0)
        raise TimeoutError(f"ComfyUI generation timed out for prompt_id={prompt_id}")

    def _generate_fal(self, prompt: str, out_path: Path, video_format: VideoFormat) -> Path:
        fal_key = os.getenv("FAL_KEY")
        if not fal_key:
            raise RuntimeError("Set FAL_KEY in .env to use fal_flux image provider.")
        model = self.profile.images.fal_model
        image_size = "portrait_16_9" if video_format == "short" else "landscape_16_9"
        headers = {"Authorization": f"Key {fal_key}", "Content-Type": "application/json"}
        payload = {"prompt": prompt, "image_size": image_size, "num_inference_steps": 4}
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"https://fal.run/{model}", headers=headers, json=payload)
            resp.raise_for_status()
            img_url = resp.json()["images"][0]["url"]
            img_bytes = client.get(img_url).content
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(img_bytes)
        return out_path

    def resolve_scene_image(
        self,
        scene: VisualScene,
        channel: ChannelConfig,
        episode_id: str,
        work_dir: Path,
        video_format: VideoFormat = "short",
    ) -> Path:
        # Always prefer an existing supplied asset in channels/<slug>/assets/<ep_id>/<scene_id>.png
        manual = self._find_manual_asset(scene, channel.slug, episode_id)
        if manual is not None:
            return manual

        out_path = work_dir / "images" / f"{scene.id}.png"
        if out_path.exists():
            return out_path

        provider = self.profile.images.provider
        if provider == "comfyui_flux":
            return self._generate_comfyui(scene.image_prompt, out_path, video_format)
        if provider == "fal_flux":
            return self._generate_fal(scene.image_prompt, out_path, video_format)
        return render_schematic_placeholder(scene, channel, out_path, video_format)
