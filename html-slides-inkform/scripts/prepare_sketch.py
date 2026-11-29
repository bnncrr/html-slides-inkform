#!/usr/bin/env python3
"""Prepare a lossless WebP on a white canvas and report its ink margins."""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps


def prepare(source, size, crop=None, thin=0, align_y="center", inset=0):
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGBA")
    if crop:
        if not (0 <= crop[0] < crop[2] <= image.width and 0 <= crop[1] < crop[3] <= image.height):
            raise ValueError(f"裁切框 {crop} 超出原图 {image.size}")
        image = image.crop(crop)
    white = Image.new("RGBA", image.size, "white")
    image = Image.alpha_composite(white, image).convert("L")
    near_white = [i if i <= 245 else 255 for i in range(256)]
    image = image.point(near_white)
    if thin:
        image = image.filter(ImageFilter.MaxFilter(2 * thin + 1))
    if not 0 <= inset < min(size) / 2:
        raise ValueError("补白量须小于画幅短边的一半")
    inner = (size[0] - 2 * inset, size[1] - 2 * inset)
    image = ImageOps.contain(image, inner, Image.Resampling.LANCZOS)
    canvas = Image.new("L", size, 255)
    free_height = size[1] - image.height
    top = free_height - inset if align_y == "bottom" else free_height // 2
    canvas.paste(image.point(near_white), ((size[0] - image.width) // 2, top))
    bbox = ImageChops.invert(canvas).getbbox()
    if not bbox:
        raise ValueError("图像没有非白像素")
    margins = (bbox[0], bbox[1], size[0] - bbox[2], size[1] - bbox[3])
    return canvas, bbox, margins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--size", type=int, nargs=2, default=(1600, 900), metavar=("W", "H"))
    parser.add_argument("--crop", type=int, nargs=4, metavar=("L", "T", "R", "B"))
    parser.add_argument("--thin", type=int, default=0, metavar="PX", help="按原图像素收细轮廓")
    parser.add_argument("--align-y", choices=("center", "bottom"), default="center")
    parser.add_argument("--inset", type=int, default=0, metavar="PX", help="画幅内额外补白")
    args = parser.parse_args()
    if min(args.size) <= 0:
        parser.error("画幅必须为正")
    if not 0 <= args.thin <= 8:
        parser.error("--thin 范围为 0–8")
    try:
        image, bbox, margins = prepare(args.source, args.size, args.crop, args.thin, args.align_y, args.inset)
        image.save(args.output, "WEBP", lossless=True, method=6)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{args.output.name} {image.width}×{image.height}；非白边界 {bbox}；"
          f"白边 {margins}；贴边 {'是' if 0 in margins else '否'}")


if __name__ == "__main__":
    main()
