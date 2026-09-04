#!/usr/bin/env python3
"""Render the homepage academic-journey map from the approved archival base."""

from __future__ import annotations

import math
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "design-assets" / "academic-journey"
OUTPUT_ZH = ROOT / "images" / "academic-journey.webp"
OUTPUT_EN = ROOT / "images" / "academic-journey-en.webp"
SCALE = 2

INK = "#173b31"
RUST = "#ad4517"
SEA = "#247d8b"
PAPER = "#f6f0e2"
LINE = "#8f9786"

SONGTI = "/opt/X11/share/system_fonts/Supplemental/Songti.ttc"
IOWAN = "/opt/X11/share/system_fonts/Supplemental/Iowan Old Style.ttc"


def font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size * SCALE, index=index)


def point(xy: tuple[int, int]) -> tuple[int, int]:
    return xy[0] * SCALE, xy[1] * SCALE


def cubic_points(
    start: tuple[int, int],
    control_a: tuple[int, int],
    control_b: tuple[int, int],
    end: tuple[int, int],
    count: int = 180,
) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    for step in range(count + 1):
        t = step / count
        mt = 1 - t
        x = (
            mt**3 * start[0]
            + 3 * mt**2 * t * control_a[0]
            + 3 * mt * t**2 * control_b[0]
            + t**3 * end[0]
        )
        y = (
            mt**3 * start[1]
            + 3 * mt**2 * t * control_a[1]
            + 3 * mt * t**2 * control_b[1]
            + t**3 * end[1]
        )
        points.append(point((round(x), round(y))))
    return points


def arrowhead(draw: ImageDraw.ImageDraw, points: list[tuple[int, int]], color: str) -> None:
    end_x, end_y = points[-1]
    prev_x, prev_y = points[-8]
    angle = math.atan2(end_y - prev_y, end_x - prev_x)
    length = 14 * SCALE
    width = 7 * SCALE
    back_x = end_x - math.cos(angle) * length
    back_y = end_y - math.sin(angle) * length
    left = (back_x + math.cos(angle + math.pi / 2) * width, back_y + math.sin(angle + math.pi / 2) * width)
    right = (back_x + math.cos(angle - math.pi / 2) * width, back_y + math.sin(angle - math.pi / 2) * width)
    draw.polygon([(end_x, end_y), left, right], fill=color)


def route(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    control_a: tuple[int, int],
    control_b: tuple[int, int],
    end: tuple[int, int],
    color: str,
    dotted: bool = False,
) -> None:
    points = cubic_points(start, control_a, control_b, end)
    if dotted:
        for index in range(0, len(points) - 11, 5):
            x, y = points[index]
            r = 2.2 * SCALE
            draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
    else:
        draw.line(points, fill=color, width=2 * SCALE, joint="curve")
    arrowhead(draw, points, color)


def clean_white(image: Image.Image, crop: tuple[int, int, int, int] | None = None) -> Image.Image:
    image = image.convert("RGBA")
    if crop:
        image = image.crop(crop)
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, a = pixels[x, y]
            whiteness = min(r, g, b)
            if whiteness > 232:
                pixels[x, y] = (r, g, b, max(0, int(a * (255 - whiteness) / 23)))
    return image


def alpha_crop(image: Image.Image) -> Image.Image:
    image = image.convert("RGBA")
    box = image.getbbox()
    return image.crop(box) if box else image


def remove_connected_white(image: Image.Image, threshold: int = 235) -> Image.Image:
    """Remove only white pixels connected to the canvas edge, preserving interior white."""
    image = image.convert("RGBA")
    width, height = image.size
    pixels = image.load()
    queue: deque[tuple[int, int]] = deque()
    seen: set[tuple[int, int]] = set()
    for x in range(width):
        queue.extend(((x, 0), (x, height - 1)))
    for y in range(height):
        queue.extend(((0, y), (width - 1, y)))
    while queue:
        x, y = queue.popleft()
        if (x, y) in seen:
            continue
        seen.add((x, y))
        r, g, b, _ = pixels[x, y]
        if min(r, g, b) < threshold:
            continue
        pixels[x, y] = (r, g, b, 0)
        if x:
            queue.append((x - 1, y))
        if x + 1 < width:
            queue.append((x + 1, y))
        if y:
            queue.append((x, y - 1))
        if y + 1 < height:
            queue.append((x, y + 1))
    return image


def load_emblem(name: str) -> Image.Image:
    if name == "seu":
        image = clean_white(Image.open(SOURCE / "seu.svg.png"), (0, 0, 390, 390))
    elif name == "oxford":
        image = remove_connected_white(Image.open(SOURCE / "oxford-arms.svg.png"))
    elif name == "uchicago":
        image = Image.open(SOURCE / "uchicago.png").convert("RGBA")
    elif name == "ruc":
        image = Image.open(SOURCE / "ruc.png").convert("RGBA").crop((0, 0, 111, 105))
        alpha = image.getchannel("A")
        recolored = Image.new("RGBA", image.size, (155, 42, 30, 0))
        recolored.putalpha(alpha)
        image = recolored
    elif name == "sass":
        image = Image.open(SOURCE / "sass.png").convert("RGBA").crop((0, 0, 105, 100))
    else:
        raise ValueError(name)
    return alpha_crop(image)


def paste_emblem(canvas: Image.Image, emblem: Image.Image, center: tuple[int, int], size: int = 50) -> None:
    cx, cy = point(center)
    max_side = size * SCALE
    ratio = min(max_side / emblem.width, max_side / emblem.height)
    resized = emblem.resize((round(emblem.width * ratio), round(emblem.height * ratio)), Image.Resampling.LANCZOS)
    canvas.alpha_composite(resized, (round(cx - resized.width / 2), round(cy - resized.height / 2)))


def marker(draw: ImageDraw.ImageDraw, center: tuple[int, int], color: str) -> None:
    x, y = point(center)
    draw.ellipse((x - 11 * SCALE, y - 11 * SCALE, x + 11 * SCALE, y + 11 * SCALE), fill=PAPER, outline=color, width=3 * SCALE)
    draw.ellipse((x - 4 * SCALE, y - 4 * SCALE, x + 4 * SCALE, y + 4 * SCALE), fill=color)


def label(
    canvas: Image.Image,
    *,
    number: str,
    city_cn: str,
    city_en: str,
    detail: str,
    emblem: Image.Image,
    origin: tuple[int, int],
    accent: str = RUST,
    emblem_size: int = 50,
) -> None:
    draw = ImageDraw.Draw(canvas, "RGBA")
    x, y = point(origin)
    paste_emblem(canvas, emblem, (origin[0] + 31, origin[1] + 45), emblem_size)
    text_x = x + 76 * SCALE
    draw.text((text_x, y), number, font=font(IOWAN, 27), fill=accent)
    city_font = font(SONGTI, 24)
    city_en_font = font(IOWAN, 20)
    draw.text((text_x, y + 29 * SCALE), city_cn, font=city_font, fill=INK)
    cn_box = draw.textbbox((0, 0), city_cn, font=city_font)
    draw.text((text_x + (cn_box[2] - cn_box[0]) + 11 * SCALE, y + 32 * SCALE), city_en, font=city_en_font, fill=INK)
    draw.text((text_x, y + 62 * SCALE), detail, font=font(SONGTI, 16), fill=accent)


def label_english(
    canvas: Image.Image,
    *,
    number: str,
    city: str,
    detail: str,
    emblem: Image.Image,
    origin: tuple[int, int],
    accent: str = RUST,
    emblem_size: int = 50,
) -> None:
    draw = ImageDraw.Draw(canvas, "RGBA")
    x, y = point(origin)
    paste_emblem(canvas, emblem, (origin[0] + 31, origin[1] + 45), emblem_size)
    text_x = x + 76 * SCALE
    draw.text((text_x, y), number, font=font(IOWAN, 27), fill=accent)
    draw.text((text_x, y + 29 * SCALE), city, font=font(IOWAN, 23), fill=INK)
    draw.text((text_x, y + 62 * SCALE), detail, font=font(IOWAN, 16), fill=accent)


def save(canvas: Image.Image, base: Image.Image, output: Path) -> None:
    final = canvas.convert("RGB").resize(base.size, Image.Resampling.LANCZOS)
    final.save(output, "WEBP", quality=92, method=6)
    print(output)


def centered_tracking(draw: ImageDraw.ImageDraw, text: str, y: int, face: ImageFont.FreeTypeFont, fill: str, width: int) -> None:
    spacing = 7 * SCALE
    advances = [draw.textlength(char, font=face) for char in text]
    total = sum(advances) + spacing * (len(text) - 1)
    x = (width - total) / 2
    for char, advance in zip(text, advances):
        draw.text((round(x), y * SCALE), char, font=face, fill=fill)
        x += advance + spacing


def main() -> None:
    base = Image.open(SOURCE / "academic-journey-base.png").convert("RGBA")
    canvas = base.resize((base.width * SCALE, base.height * SCALE), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(canvas, "RGBA")

    # A single, legible progression: Nanjing → Oxford → Beijing, with Chicago
    # as a concurrent 03 visiting stage, followed by Beijing → Shanghai in blue.
    # Arrow tips stop just outside each destination marker so the direction
    # remains unmistakable after the markers are drawn above the routes.
    route(draw, (658, 595), (520, 560), (340, 470), (172, 438), RUST)
    route(draw, (158, 438), (350, 430), (535, 238), (790, 397), RUST)
    route(draw, (804, 404), (1025, 346), (1260, 385), (1376, 512), RUST, dotted=True)
    route(draw, (804, 404), (824, 468), (770, 552), (722, 589), SEA)

    title_font = font(IOWAN, 38)
    centered_tracking(draw, "ACADEMIC JOURNEY", 66, title_font, INK, canvas.width)
    line_y = 126 * SCALE
    draw.line((515 * SCALE, line_y, 730 * SCALE, line_y), fill=(74, 96, 83, 145), width=1 * SCALE)
    draw.line((942 * SCALE, line_y, 1157 * SCALE, line_y), fill=(74, 96, 83, 145), width=1 * SCALE)
    draw.ellipse((831 * SCALE, 122 * SCALE, 839 * SCALE, 130 * SCALE), outline=(74, 96, 83, 170), width=1 * SCALE)
    draw.line((839 * SCALE, line_y, 942 * SCALE, line_y), fill=(74, 96, 83, 145), width=1 * SCALE)
    draw.line((730 * SCALE, line_y, 831 * SCALE, line_y), fill=(74, 96, 83, 145), width=1 * SCALE)

    for location, color in [((658, 595), RUST), ((158, 438), RUST), ((804, 404), RUST), ((1386, 521), RUST), ((716, 602), SEA)]:
        marker(draw, location, color)

    canvas_zh = canvas.copy()
    label(canvas_zh, number="01", city_cn="南京", city_en="Nanjing", detail="本科 · 2016—2020", emblem=load_emblem("seu"), origin=(495, 630), emblem_size=50)
    label(canvas_zh, number="02", city_cn="牛津", city_en="Oxford", detail="硕士 · 2020—2021", emblem=load_emblem("oxford"), origin=(65, 470), emblem_size=42)
    label(canvas_zh, number="03", city_cn="北京", city_en="Beijing", detail="博士 · 2022—2026", emblem=load_emblem("ruc"), origin=(744, 280), emblem_size=48)
    label(canvas_zh, number="03", city_cn="芝加哥", city_en="Chicago", detail="访问 · 2024—2025", emblem=load_emblem("uchicago"), origin=(1260, 555), emblem_size=48)
    label(canvas_zh, number="04", city_cn="上海", city_en="Shanghai", detail="助理研究员", emblem=load_emblem("sass"), origin=(735, 635), accent=SEA, emblem_size=49)
    save(canvas_zh, base, OUTPUT_ZH)

    canvas_en = canvas.copy()
    label_english(canvas_en, number="01", city="Nanjing", detail="B.A. · 2016—2020", emblem=load_emblem("seu"), origin=(495, 630), emblem_size=50)
    label_english(canvas_en, number="02", city="Oxford", detail="M.Sc. · 2020—2021", emblem=load_emblem("oxford"), origin=(65, 470), emblem_size=42)
    label_english(canvas_en, number="03", city="Beijing", detail="Ph.D. · 2022—2026", emblem=load_emblem("ruc"), origin=(744, 280), emblem_size=48)
    label_english(canvas_en, number="03", city="Chicago", detail="Visiting · 2024—2025", emblem=load_emblem("uchicago"), origin=(1260, 555), emblem_size=48)
    label_english(canvas_en, number="04", city="Shanghai", detail="Assistant Research Fellow", emblem=load_emblem("sass"), origin=(735, 635), accent=SEA, emblem_size=49)
    save(canvas_en, base, OUTPUT_EN)


if __name__ == "__main__":
    main()
