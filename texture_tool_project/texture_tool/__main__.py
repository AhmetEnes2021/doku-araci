"""Command-line interface.

Example:
    python -m texture_tool input.png --output-dir output/ --strength 2.0 --tile --ao
"""

import argparse
import os
import sys
import time

import numpy as np
from PIL import Image

from .maps import (DEFAULT_SIGMAS, DEFAULT_WEIGHTS, ambient_occlusion,
                   height_map, normal_map, to_uint8_gray)


def build_parser():
    p = argparse.ArgumentParser(
        prog="python -m texture_tool",
        description="Generates a height map, a normal map and AO from a material image.")
    p.add_argument("input", help="Input image (png, jpg ...)")
    p.add_argument("--output-dir", default="output", help="Folder the outputs are written to (default: output)")
    p.add_argument("--strength", type=float, default=2.0, help="Normal map strength (default: 2.0)")
    p.add_argument("--invert", action="store_true", help="Invert the height (light-colored mortar etc.)")
    p.add_argument("--tile", action="store_true", help="Tileable mode: wrap padding at the edges")
    p.add_argument("--ao", action="store_true", help="Also generate an ambient occlusion map")
    p.add_argument("--flip-y", action="store_true", help="Flip the green channel of the normal map (DirectX / Unreal)")
    p.add_argument("--remove-lighting", action=argparse.BooleanOptionalAction, default=True,
                   help="Remove the lighting with a high-pass filter (on by default; use --no-remove-lighting to turn it off)")
    p.add_argument("--lighting-sigma", type=float, default=None,
                   help="Sigma for lighting removal (default: longer side / 16)")
    p.add_argument("--sigmas", type=float, nargs="+", default=list(DEFAULT_SIGMAS),
                   help="Sigmas for multi-scale detail (default: 1 4 12)")
    p.add_argument("--weights", type=float, nargs="+", default=list(DEFAULT_WEIGHTS),
                   help="Weights matching the sigmas (default: 0.5 0.3 0.2)")
    p.add_argument("--ao-sigma", type=float, default=8.0, help="Blur sigma for AO (default: 8)")
    p.add_argument("--preview", action="store_true", help="Open the pygame light preview")
    return p


def save_maps(folder, name, height, normal_rgb, ao=None):
    """Save the maps as 8-bit PNG files and return their paths.
    Shared so that the command line and the interface use the same file names."""
    os.makedirs(folder, exist_ok=True)
    paths = {
        "height": os.path.join(folder, f"{name}_height.png"),
        "normal": os.path.join(folder, f"{name}_normal.png"),
    }
    Image.fromarray(to_uint8_gray(height)).save(paths["height"])
    Image.fromarray(normal_rgb).save(paths["normal"])
    if ao is not None:
        paths["ao"] = os.path.join(folder, f"{name}_ao.png")
        Image.fromarray(to_uint8_gray(ao)).save(paths["ao"])
    return paths


def main(argv=None):
    args = build_parser().parse_args(argv)

    if len(args.sigmas) != len(args.weights):
        print("Error: --sigmas and --weights must have the same number of values.")
        return 2
    if not os.path.isfile(args.input):
        print(f"Error: input file not found: {args.input}")
        return 2

    rgb = np.asarray(Image.open(args.input).convert("RGB"))
    name = os.path.splitext(os.path.basename(args.input))[0]
    print(f"Input: {args.input}  ({rgb.shape[1]}x{rgb.shape[0]})")

    start = time.perf_counter()
    height = height_map(rgb, remove_lighting=args.remove_lighting, lighting_sigma=args.lighting_sigma,
                        sigmas=args.sigmas, weights=args.weights,
                        invert=args.invert, tile=args.tile)
    normal = normal_map(height, args.strength, args.flip_y, args.tile)
    ao = ambient_occlusion(height, args.ao_sigma, args.tile) if args.ao else None
    paths = save_maps(args.output_dir, name, height, normal, ao)

    elapsed = time.perf_counter() - start
    for kind, path in paths.items():
        print(f"  {kind:<7}-> {path}")
    print(f"Time: {elapsed:.2f} s")

    if args.preview:
        from .preview import run_preview
        # The preview always interprets the normal map in OpenGL style.
        preview_normal = normal_map(height, args.strength, False, args.tile) if args.flip_y else normal
        return run_preview(rgb, height, preview_normal)
    return 0


if __name__ == "__main__":
    sys.exit(main())
