"""Generates a synthetic stone texture with no copyright issues (examples/stone.png).

Run (from the texture_tool_project folder):  python -m examples.generate_sample_texture

Method: Voronoi cells around random center points = stones. If the distances
from a pixel to its two nearest centers are almost equal, the pixel is on the
border between two stones -> dark mortar. Blurred noise is added on top (stone
surface roughness). Distances and blurring are computed with "wrap", so the
texture is tileable.
"""

import os

import numpy as np
from PIL import Image

from texture_tool.operations import gaussian_blur, normalize_01

SIZE = 512
STONE_COUNT = 36


def stone_texture(size=SIZE, stone_count=STONE_COUNT, seed=7):
    rng = np.random.default_rng(seed)
    centers = rng.random((stone_count, 2)) * size
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)

    # Distance from every pixel to every center (tileable, i.e. wrapping around the edges): (H, W, N)
    dy = np.abs(y[..., None] - centers[:, 0])
    dx = np.abs(x[..., None] - centers[:, 1])
    dy = np.minimum(dy, size - dy)
    dx = np.minimum(dx, size - dx)
    distance = np.sqrt(dx ** 2 + dy ** 2)

    ordered = np.sort(distance, axis=-1)
    border = ordered[..., 1] - ordered[..., 0]        # 0 = exactly on the border of two stones
    which_stone = np.argmin(distance, axis=-1)

    # Stone profile: 0 at the border, a dome rising smoothly to 1 inside
    dome = np.clip(border / 14.0, 0, 1) ** 0.6

    # Surface roughness: blurred noise at two scales
    fine = normalize_01(gaussian_blur(rng.random((size, size)), 1.2, tile=True))
    coarse = normalize_01(gaussian_blur(rng.random((size, size)), 6.0, tile=True))
    roughness = 0.6 * fine + 0.4 * coarse

    # Give every stone a slightly different tone
    stone_tone = 0.75 + 0.25 * rng.random(stone_count)
    brightness = dome * stone_tone[which_stone] * (0.7 + 0.3 * roughness)
    brightness = gaussian_blur(brightness, 0.8, tile=True)

    # Gray-brown coloring (dark mortar, light stone)
    stone_color = np.array([0.62, 0.58, 0.52])
    mortar_color = np.array([0.16, 0.14, 0.12])
    p = brightness[..., None]
    rgb = mortar_color * (1 - p) + stone_color * p * (0.85 + 0.3 * roughness[..., None])
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


if __name__ == "__main__":
    folder = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(folder, "stone.png")
    Image.fromarray(stone_texture()).save(path)
    print(f"Sample texture saved: {path}")
