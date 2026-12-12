from datetime import datetime, timedelta, timezone
from io import BytesIO
import os
from pathlib import Path
import re
from google import genai
from google.genai import types
from PIL import Image

MODEL_ID = "gemini-nano-banana-3"
JST = timezone(timedelta(hours=9))
MAX_ITEMS = 3

STYLES = [
    (
        "ps1",
        "1990s Japanese PlayStation 1 jewel case front and back covers. "
        "Back cover screenshots must be chunky, low-poly PS1 graphics (around 320x240 feel) "
        "with rough textures and visible polygons, not PS2 quality.",
    ),
    (
        "sfc",
        "1990s Japanese Super Famicom box front and back covers with 16-bit style "
        "game screenshots and retro Japanese packaging layout on the back.",
    ),
    (
        "gbc",
        "1990s/2000s Japanese Game Boy Color box front and back covers with colorful "
        "handheld game screenshots on the back.",
    ),
]


def resolve_date() -> str:
    if os.environ.get("TARGET_DATE"):
        return os.environ["TARGET_DATE"].strip()
    branch = os.environ.get("BRANCH_NAME", "")
    m = re.search(r"(\d{4}-\d{2}-\d{2})", branch)
    if m:
        return m.group(1)
    return datetime.now(JST).strftime("%Y-%m-%d")


def split_scenarios(md_text: str) -> list[tuple[str, str]]:
    # `## ` 見出し単位でシナリオを分割（見出しがない場合は全文を1本として扱う）
    parts = re.split(r"(?m)^##\s+", md_text)
    items: list[tuple[str, str]] = []
    for block in parts[1:]:
        lines = block.strip().splitlines()
        if not lines:
            continue
        title = lines[0].strip()
        body = "\n".join(lines[1:]).strip()
        items.append((title, body))

    if not items and md_text.strip():
        items.append(("Scenario", md_text.strip()))

    return items[:MAX_ITEMS]


def build_prompt(title: str, body: str, style_desc: str) -> str:
    return f"""
Create a Japanese retro video game package design showing both the front and back covers side by side on a clean tabletop.
{style_desc}

Design goals:
- Make the main characters expressive, charming, and eye-catching so the game looks fun to play.
- Include an engaging Japanese game title, short blurb, and 4 game screenshots on the back cover.

Scenario Title: {title}
Scenario Details:
{body}
""".strip()


def generate_one_image(client: genai.Client, prompt: str, out_path: Path) -> None:
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio="16:9",
            ),
        ),
    )

    for part in response.parts or []:
        if part.inline_data and part.inline_data.data:
            image = Image.open(BytesIO(part.inline_data.data))
            image.save(out_path)
            print(f"Saved {out_path}")
            return

    text_fallback = getattr(response, "text", None)
    raise RuntimeError(f"No image returned for {out_path}. Response text: {text_fallback}")


def main() -> None:
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set.")

    date_str = resolve_date()
    scenario_path = Path(f"scenarios/{date_str}.md")
    if not scenario_path.exists():
        print(f"Scenario file not found: {scenario_path}. Skipping.")
        return

    out_dir = Path(f"scenarios/images/{date_str}")
    out_dir.mkdir(parents=True, exist_ok=True)

    scenarios = split_scenarios(scenario_path.read_text(encoding="utf-8"))
    client = genai.Client()

    for idx, (title, body) in enumerate(scenarios):
        slug, style_desc = STYLES[idx % len(STYLES)]
        out_path = out_dir / f"{idx + 1:02d}_{slug}.png"
        if out_path.exists():
            print(f"Already exists, skipping: {out_path}")
            continue

        prompt = build_prompt(title, body, style_desc)
        generate_one_image(client, prompt, out_path)


if __name__ == "__main__":
    main()
