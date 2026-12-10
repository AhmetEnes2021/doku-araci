"""Height map, normal map and ambient occlusion generation.

Everything here chains the hand-written steps from operations.py.
"""

import numpy as np

from .operations import (equalize_histogram, gaussian_blur, high_pass,
                         normalize_01, sobel, to_grayscale)

DEFAULT_SIGMAS = (1.0, 4.0, 12.0)     # fine, medium, coarse detail
DEFAULT_WEIGHTS = (0.5, 0.3, 0.2)


def default_lighting_sigma(shape):
    """Pick the sigma for lighting removal: 1/16 of the longer side of the image.
    Structures larger than this count as "light", smaller ones as "texture"."""
    return max(shape[0], shape[1]) / 16.0


def height_map(rgb, remove_lighting=True, lighting_sigma=None,
               sigmas=DEFAULT_SIGMAS, weights=DEFAULT_WEIGHTS,
               invert=False, tile=False):
    """Build a height map in the 0-1 range from a color image.
    See height_map_steps for the details of each step."""
    return height_map_steps(rgb, remove_lighting, lighting_sigma, sigmas, weights,
                            invert, tile)["height"]


def height_map_steps(rgb, remove_lighting=True, lighting_sigma=None,
                     sigmas=DEFAULT_SIGMAS, weights=DEFAULT_WEIGHTS,
                     invert=False, tile=False, progress=None):
    """Build the height map and also return every intermediate step in a dict,
    because the interface (and a presentation) shows what each step does to the
    image.

    Assumption: light = high, dark = low (the stone face is light, the gaps are
    dark). Steps:
      1. Grayscale              : one "brightness = height" channel instead of color.
      2. Lighting removal       : a high-pass filter removes the light gradient of the photo.
      3. Histogram equalization : spreads the contrast over 0-255.
      4. Multi-scale detail     : weighted sum of versions blurred with different sigmas.
      5. (optional) invert      : flips the height, e.g. for light-colored mortar.

    Returned dict: "gray", "lighting_removed" (None when removal is off),
    "equalized", "scales" [(sigma, weight, blurred), ...], "height".
    The gray steps are in the 0-255 range, the others in 0-1.

    progress: optional function progress(step, fraction) that tells the
    interface how far the computation has got. step is "gray",
    "lighting_removed", "equalized", then "scale" for every sigma; fraction is
    the finished part of that step (0-1), and 1.0 means the step is done. It
    does not change the result.
    """
    def report(step, fraction=1.0):
        if progress is not None:
            progress(step, fraction)

    def within(step):
        """Progress function for a long step that reports while it runs."""
        if progress is None:
            return None
        return lambda fraction: progress(step, fraction) if fraction < 1.0 else None
    if len(sigmas) != len(weights):
        raise ValueError("sigmas and weights must have the same number of values.")

    steps = {"gray": to_grayscale(rgb), "lighting_removed": None}
    gray = steps["gray"]
    report("gray")

    if remove_lighting:
        if lighting_sigma is None:
            lighting_sigma = default_lighting_sigma(gray.shape)
        gray = high_pass(gray, lighting_sigma, tile, within("lighting_removed"))
        gray = normalize_01(gray) * 255.0         # back to 0-255 before equalization
        steps["lighting_removed"] = gray
        report("lighting_removed")

    equalized = equalize_histogram(gray) / 255.0
    steps["equalized"] = equalized
    report("equalized")

    total = np.zeros_like(equalized)
    steps["scales"] = []
    for sigma, weight in zip(sigmas, weights):
        blurred = gaussian_blur(equalized, sigma, tile, within("scale"))
        steps["scales"].append((sigma, weight, blurred))
        total += weight * blurred
        report("scale")
    height = normalize_01(total)

    if invert:
        height = 1.0 - height
    steps["height"] = height
    return steps


def normal_vectors(height, strength=2.0, tile=False):
    """Compute a unit surface normal (nx, ny, nz) for every pixel.

    If the surface rises to the right (gx > 0) the normal tilts to the left,
    hence the minus sign: n = normalize(-gx * strength, -gy * strength, 1).
    A flat surface gives (0, 0, 1). A larger strength makes slopes look
    steeper. The Y axis points up (OpenGL style).
    """
    gx, gy = sobel(height, tile)
    n = np.stack([-gx * strength, -gy * strength, np.ones_like(gx)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def normal_map(height, strength=2.0, flip_y=False, tile=False):
    """Turn the normal vectors into an 8-bit RGB image.

    The vector components are in [-1, 1]; a color is in [0, 255]:
        color = (n * 0.5 + 0.5) * 255
    A flat surface (0, 0, 1) -> (128, 128, 255): the familiar blue of normal
    maps. flip_y=True flips the green channel (DirectX / Unreal style).
    """
    n = normal_vectors(height, strength, tile)
    if flip_y:
        n[..., 1] = -n[..., 1]
    color = (n * 0.5 + 0.5) * 255.0
    # A zero component lands exactly on 127.5; round to 6 decimals first so that
    # floating-point noise such as -2e-16 does not push it down to 127.
    color = np.floor(np.round(color, 6) + 0.5)
    return np.clip(color, 0, 255).astype(np.uint8)


def ambient_occlusion(height, sigma=8.0, tile=False, progress=None):
    """Build a simple ambient occlusion map.

    Idea: a pixel that is lower than the average of its surroundings (the wide
    blur) lies in a pit and misses part of the ambient light.
        difference = blurred - height   (positive = pit)
    Negative parts (peaks) are clipped to 0 and the result is scaled so that
    the deepest pit is 1. Output: 1 = fully open (white), 0 = most occluded
    (black). (progress: see gaussian_blur in operations.py.)
    """
    difference = np.clip(gaussian_blur(height, sigma, tile, progress) - height, 0, None)
    largest = difference.max()
    if largest < 1e-12:                     # no pit at all (e.g. a flat surface)
        return np.ones_like(difference)
    return 1.0 - difference / largest


def to_uint8_gray(array_01):
    """Convert a map in the 0-1 range to 8-bit gray that can be saved."""
    return np.clip(np.floor(array_01 * 255.0 + 0.5), 0, 255).astype(np.uint8)
