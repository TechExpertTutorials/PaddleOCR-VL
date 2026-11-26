import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

documents = [
    "dl1.jpg",
    "sample.jpg",
]

output_dir = Path("output")
scale = 3       # image upscale factor
font_scale = 2  # 2x larger overlay text

color_map = {
    "text": (0, 220, 130),
    "header_image": (255, 165, 0),
    "image": (70, 150, 255),
    "footer": (240, 80, 80),
    "table": (180, 110, 255),
    "formula": (255, 210, 50),
    "seal": (255, 90, 140),
}


def load_font(size: int) -> ImageFont.ImageFont:
    # Try common TrueType fonts first so large sizes render crisply; fall back to default
    candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def measure_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def find_json(img_path: Path, folder: Path) -> Path | None:
    for candidate in (
        folder / f"{img_path.stem}_res.json",
        folder / f"{img_path.name}_res.json",
        folder / f"{img_path.stem}.json",
    ):
        if candidate.exists():
            return candidate

    for json_file in folder.glob("*.json"):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if data.get("input_path") in (str(img_path), img_path.name):
                return json_file
        except Exception:
            continue
    return None


def save_tables_html(img_path: Path, blocks: list[dict], out_html: Path) -> None:
    table_blocks = [
        b for b in blocks
        if b.get("block_label") == "table" or "<table" in (b.get("block_content") or "").lower()
    ]

    if not table_blocks:
        print(f"No <table> blocks found in {img_path.name}; skipping HTML export.")
        return

    sections = []
    for idx, block in enumerate(table_blocks, start=1):
        raw_html = (block.get("block_content") or "").strip()
        sections.append(
            f"<section>\n"
            f"  <h2>Table {idx} (block_id: {block.get('block_id')})</h2>\n"
            f"  {raw_html}\n"
            f"</section>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Extracted Tables - {img_path.name}</title>
  <style>
    body {{
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      margin: 2rem;
      background: #f8fafc;
      color: #0f172a;
    }}
    h1 {{ font-size: 1.4rem; margin-bottom: 1rem; }}
    h2 {{ font-size: 1.1rem; margin-top: 1.5rem; color: #334155; }}
    table {{
      border-collapse: collapse;
      width: 100%;
      max-width: 800px;
      background: #ffffff;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    }}
    th, td {{
      border: 1px solid #cbd5e1;
      padding: 0.6rem 0.85rem;
      text-align: left;
    }}
    th {{
      background: #e2e8f0;
      font-weight: 600;
    }}
    tr:nth-child(even) td {{
      background: #f8fafc;
    }}
  </style>
</head>
<body>
  <h1>Extracted Table Data: {img_path.name}</h1>
  {"".join(sections)}
</body>
</html>
"""
    out_html.write_text(html_doc, encoding="utf-8")
    print(f"Saved HTML table file: {out_html}")


def process_document(img_path: Path, json_path: Path, folder: Path, scale: int = 3, font_scale: int = 2) -> None:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    blocks = data.get("parsing_res_list", [])

    out_html = folder / f"{img_path.stem}_tables.html"
    save_tables_html(img_path, blocks, out_html)

    orig = Image.open(img_path).convert("RGB")
    img = orig.resize((orig.width * scale, orig.height * scale), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(img)

    base_font_size = 11 * font_scale  # 2x larger than before
    font = load_font(base_font_size)

    for item in blocks:
        bbox = item.get("block_bbox")
        if not bbox or len(bbox) < 4:
            continue

        x1, y1, x2, y2 = [int(v * scale) for v in bbox[:4]]
        label = item.get("block_label", "block")
        order = item.get("block_order")
        block_id = item.get("block_id")
        content = (item.get("block_content") or "").strip()
        color = color_map.get(label, (255, 255, 0))

        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)

        # 1. Header badge (2x text size)
        header = f"#{order if order is not None else f'id:{block_id}'} {label}"
        hw, hh = measure_text(draw, header, font)
        hy = max(0, y1 - (hh + 8))
        draw.rectangle([x1, hy, x1 + hw + 10, hy + hh + 6], fill=color)
        draw.text((x1 + 5, hy + 2), header, fill=(0, 0, 0), font=font)

        # 2. Content callout box (2x text size)
        if "<table" in content.lower():
            display_text = f"[HTML Table -> saved to {out_html.name}]"
        elif content:
            display_text = content
        else:
            display_text = "[empty block_content]"

        lines = display_text.splitlines() or [display_text]
        line_metrics = [measure_text(draw, line, font) for line in lines]
        max_lw = max((w for w, _ in line_metrics), default=20)
        line_step = max((h for _, h in line_metrics), default=base_font_size) + 6

        box_w = max_lw + 14
        box_h = len(lines) * line_step + 8

        tx = min(x1, max(0, img.width - box_w))
        ty = y2 + 6 if (y2 + 6 + box_h <= img.height) else max(0, y1 + hh + 10)

        draw.rectangle([tx, ty, tx + box_w, ty + box_h], fill=(12, 14, 20), outline=color, width=2)
        for idx, line in enumerate(lines):
            text_color = (255, 255, 255) if content else (150, 150, 160)
            draw.text((tx + 7, ty + 4 + idx * line_step), line, fill=text_color, font=font)

    out_img = folder / f"{img_path.stem}_content_overlay.png"
    img.save(out_img)
    print(f"Saved overlay image: {out_img}")


for doc in documents:
    img_path = Path(doc)
    if not img_path.exists():
        print(f"Missing image: {img_path}")
        continue

    json_path = find_json(img_path, output_dir)
    if not json_path:
        print(f"No JSON found in {output_dir} for {img_path}")
        continue

    process_document(img_path, json_path, output_dir, scale=scale, font_scale=font_scale)