"""Tests for texture_tool. No camera or real photo is needed.

Run (from the texture_tool_project folder):  python test_operations.py
(if pytest is installed: python -m pytest test_operations.py)
"""

import sys
import time

import numpy as np

from texture_tool.maps import (ambient_occlusion, height_map, height_map_steps,
                               normal_map, normal_vectors)
from texture_tool.operations import (convolve, equalize_histogram,
                                     gaussian_blur, gaussian_kernel_1d,
                                     gaussian_kernel_2d, sobel, to_grayscale)
from texture_tool.preview import (build_preview_data, compare,
                                  decode_normal_map, light_direction, shade)

RNG = np.random.default_rng(42)


def reference_convolve(image, kernel):
    """Slow but obvious double-loop reference for verification (reflect padding).
    NOT used in the main code; it only checks that the fast version is correct."""
    kh, kw = kernel.shape
    padded = np.pad(image, ((kh // 2, kh // 2), (kw // 2, kw // 2)), mode="reflect")
    h, w = image.shape
    result = np.zeros((h, w))
    for y in range(h):
        for x in range(w):
            total = 0.0
            for i in range(kh):
                for j in range(kw):
                    total += kernel[i, j] * padded[y + i, x + j]
            result[y, x] = total
    return result


# ------------------------------------------------------------------ grayscale

def test_grayscale_pure_colors():
    rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]]], dtype=np.uint8)
    gray = to_grayscale(rgb)
    assert np.allclose(gray[0], [0.299 * 255, 0.587 * 255, 0.114 * 255, 255.0])


# ---------------------------------------------------------------- convolution

def test_identity_kernel_keeps_image():
    g = RNG.random((20, 17)) * 255
    identity = np.zeros((3, 3))
    identity[1, 1] = 1.0
    assert np.allclose(convolve(g, identity), g)
    assert np.allclose(convolve(g, identity, tile=True), g)


def test_box_kernel_averages():
    g = RNG.random((10, 10))
    box = np.ones((3, 3)) / 9.0
    result = convolve(g, box)
    # at an interior pixel the result must be the mean of the 3x3 neighborhood
    assert np.isclose(result[4, 6], g[3:6, 5:8].mean())
    # the mean of a constant image is the image itself
    assert np.allclose(convolve(np.full((6, 6), 7.0), box), 7.0)


def test_convolve_matches_reference():
    g = RNG.random((12, 9))
    for kernel in (np.ones((3, 3)) / 9, RNG.random((5, 3)), RNG.random((1, 7))):
        assert np.allclose(convolve(g, kernel), reference_convolve(g, kernel))


# ------------------------------------------------------------------- Gaussian

def test_gaussian_kernel_sums_to_one_and_is_symmetric():
    for sigma in (0.5, 1.0, 2.5, 6.0):
        k1 = gaussian_kernel_1d(sigma)
        k2 = gaussian_kernel_2d(sigma)
        assert np.isclose(k1.sum(), 1.0) and np.isclose(k2.sum(), 1.0)
        assert np.allclose(k1, k1[::-1])
        assert np.allclose(k2, k2.T) and np.allclose(k2, k2[::-1, ::-1])
        assert np.argmax(k1) == len(k1) // 2          # the peak is in the middle


def test_separable_gaussian_matches_2d():
    g = RNG.random((30, 25))
    sigma = 1.5
    assert np.allclose(gaussian_blur(g, sigma), convolve(g, gaussian_kernel_2d(sigma)))


def test_fft_gaussian_matches_direct():
    """A large sigma goes through the FFT; the result must equal the plain
    shifted-array convolution, also in tile (wrap) mode."""
    g = RNG.random((60, 45)) * 255
    sigma = 8.0                                  # kernel length 49 -> FFT path
    k = gaussian_kernel_1d(sigma)
    for tile in (False, True):
        direct = convolve(convolve(g, k[np.newaxis, :], tile), k[:, np.newaxis], tile)
        assert np.abs(gaussian_blur(g, sigma, tile) - direct).max() < 1e-9


# ---------------------------------------------------------------------- Sobel

def test_sobel_vertical_edge():
    g = np.zeros((9, 9))
    g[:, 5:] = 1.0                                    # dark left, light right: vertical edge
    gx, gy = sobel(g)
    assert gx[4, 4] > 3.0 and gx[4, 5] > 3.0          # large horizontal gradient at the edge (4)
    assert np.allclose(gx[:, :3], 0) and np.allclose(gx[:, 7:], 0)   # 0 away from the edge
    assert np.allclose(gy, 0)                         # vertical gradient is 0 everywhere


def test_sobel_horizontal_edge_y_up():
    g = np.zeros((9, 9))
    g[:4, :] = 1.0                                    # light top, dark bottom
    gx, gy = sobel(g)
    assert np.allclose(gx, 0)
    assert gy[4, 4] > 3.0                             # rising upward -> gy is positive


# ----------------------------------------------------------------- normal map

def test_flat_image_gives_blue_normal_map():
    for flip_y in (False, True):
        n = normal_map(np.full((16, 16), 0.4), strength=5.0, flip_y=flip_y)
        assert n.dtype == np.uint8
        assert np.all(n == np.array([128, 128, 255], dtype=np.uint8))


def test_sloped_height_map_tilts_normal_x():
    ramp = np.tile(np.linspace(0, 1, 32), (32, 1))   # surface rising from left to right
    n = normal_map(ramp, strength=2.0)
    inner = n[2:-2, 2:-2].astype(int)
    assert np.all(inner[..., 0] < 128)                # the normal tilts left (-x)
    assert np.all(inner[..., 1] == 128)               # no slope in y
    # a larger strength gives a larger tilt
    n_strong = normal_map(ramp, strength=8.0)
    assert n_strong[16, 16, 0] < n[16, 16, 0]


def test_flip_y_flips_green_channel():
    ramp = np.tile(np.linspace(0, 1, 32)[:, None], (1, 32))   # rising from top to bottom
    gl = normal_map(ramp)
    dx = normal_map(ramp, flip_y=True)
    assert gl[16, 16, 1] > 128 and dx[16, 16, 1] < 128
    assert abs(int(gl[16, 16, 1]) + int(dx[16, 16, 1]) - 255) <= 1
    assert np.array_equal(gl[..., 0], dx[..., 0]) and np.array_equal(gl[..., 2], dx[..., 2])


def test_normal_vectors_have_unit_length():
    n = normal_vectors(RNG.random((20, 20)), strength=3.0)
    assert np.allclose(np.linalg.norm(n, axis=-1), 1.0)


# ---------------------------------------------------------------- tile (wrap)

def test_tile_mode_is_shift_equivariant():
    """Wrap padding treats the image as a ring: shifting first and then
    processing must give the same result as processing and then shifting.
    This means the left and right edges are processed as a continuation of
    each other (no seam)."""
    g = RNG.random((40, 48)) * 255
    k = 17
    assert np.allclose(gaussian_blur(np.roll(g, k, axis=1), 3.0, tile=True),
                       np.roll(gaussian_blur(g, 3.0, tile=True), k, axis=1))
    rgb = np.stack([g] * 3, axis=-1)
    h1 = height_map(np.roll(rgb, k, axis=1), tile=True)
    h2 = np.roll(height_map(rgb, tile=True), k, axis=1)
    assert np.allclose(h1, h2)
    assert np.array_equal(normal_map(np.roll(h2, 5, axis=0), tile=True),
                          np.roll(normal_map(h2, tile=True), 5, axis=0))
    # in reflect mode this equality breaks (a seam appears)
    assert not np.allclose(gaussian_blur(np.roll(g, k, axis=1), 3.0, tile=False),
                           np.roll(gaussian_blur(g, 3.0, tile=False), k, axis=1))


def test_tile_edge_continuity():
    """In an image whose left and right edges differ, in tile mode the
    difference between the last and the first column must be as small as the
    differences between neighboring columns inside the image."""
    g = np.zeros((20, 40))
    g[:, :20] = 1.0                                   # light left half, dark right half
    b = gaussian_blur(g, 4.0, tile=True)
    seam = np.abs(b[:, 0] - b[:, -1]).max()
    largest_inner = np.abs(np.diff(b, axis=1)).max()
    assert seam <= largest_inner + 1e-9
    # with wrap the edges are neighbors: the dark right edge darkens the left edge a little
    assert b[10, 0] < 0.99


# ----------------------------------------------------- histogram equalization

def test_histogram_equalization_spreads_range():
    g = RNG.integers(100, 141, size=(64, 64)).astype(float)   # narrow range: 100-140
    e = equalize_histogram(g)
    assert e.min() == 0.0 and e.max() == 255.0
    # the ordering is preserved (monotonic mapping)
    assert np.all(np.diff(e.ravel()[np.argsort(g.ravel(), kind="stable")]) >= 0)


def test_histogram_equalization_constant_image_does_not_crash():
    assert np.allclose(equalize_histogram(np.full((5, 5), 80.0)), 80.0)


# ---------------------------------------------------------- height map and AO

def test_height_map_range_and_invert():
    rgb = (RNG.random((32, 32, 3)) * 255).astype(np.uint8)
    h = height_map(rgb)
    assert h.shape == (32, 32) and np.isclose(h.min(), 0) and np.isclose(h.max(), 1)
    assert np.allclose(height_map(rgb, invert=True), 1 - h)


def test_lighting_removal_removes_gradient():
    """A photo that gets brighter toward the right: without lighting removal
    the right side comes out 'high'; with it, the mean height of the left and
    right sides gets close."""
    texture = RNG.random((64, 64)) * 40
    light = np.tile(np.linspace(0, 200, 64), (64, 1))
    rgb = np.stack([texture + light] * 3, axis=-1)
    raw_gap = abs(height_map(rgb, remove_lighting=False)[:, :16].mean()
                  - height_map(rgb, remove_lighting=False)[:, -16:].mean())
    cleaned = height_map(rgb, remove_lighting=True, lighting_sigma=4)
    cleaned_gap = abs(cleaned[:, 8:24].mean() - cleaned[:, -24:-8].mean())
    assert cleaned_gap < raw_gap / 3


def test_ao_darkens_pits():
    h = np.ones((31, 31))
    h[13:18, 13:18] = 0.0                             # a pit in the middle
    ao = ambient_occlusion(h, sigma=4.0)
    assert ao[15, 15] < 0.2 and np.isclose(ao[0, 0], 1.0)
    assert np.allclose(ambient_occlusion(np.full((8, 8), 0.5)), 1.0)   # flat: no occlusion


# ------------------------------------------------------------ progress report

def test_progress_reports_do_not_change_result():
    """The interface follows the computation through optional progress
    functions. They must not change any result, and the reported fractions
    must only grow and end at 1."""
    g = RNG.random((40, 40))
    fractions = []
    assert np.array_equal(gaussian_blur(g, 3.0, progress=fractions.append), gaussian_blur(g, 3.0))
    assert fractions == sorted(fractions) and fractions[-1] == 1.0
    rgb = (RNG.random((32, 32, 3)) * 255).astype(np.uint8)
    steps = []
    h = height_map_steps(rgb, progress=lambda step, f: steps.append((step, f)))["height"]
    assert np.array_equal(h, height_map(rgb))
    finished = [step for step, f in steps if f == 1.0]
    assert finished == ["gray", "lighting_removed", "equalized", "scale", "scale", "scale"]
    assert all(0.0 <= f <= 1.0 for _, f in steps)


# ------------------------------------------------------- preview computations

def test_lambert_shading():
    flat = np.zeros((4, 4, 3))
    flat[..., 2] = 1.0
    color = np.ones((4, 4, 3))
    assert np.allclose(shade(color, flat, np.array([0.0, 0.0, 1.0])), 1.0)   # light from above
    # light from below the surface -> only the ambient light remains
    assert np.all(shade(color, flat, np.array([0.0, 0.0, -1.0])) < 0.2)
    L = light_direction(100, 50, 50, 50, 50)          # mouse on the right -> light +x
    assert L[0] > 0 and np.isclose(L[1], 0) and L[2] > 0 and np.isclose(np.linalg.norm(L), 1)
    assert light_direction(50, 0, 50, 50, 50)[1] > 0  # mouse at the top -> light +y
    assert np.allclose(decode_normal_map(np.array([[[128, 128, 255]]], dtype=np.uint8)),
                       [0, 0, 1], atol=0.01)


def test_compare_plain_is_flat_and_mapped_has_relief():
    """A single-colored texture with a bump in the middle: the plain image must
    have the same brightness everywhere (no maps), and in the mapped image the
    side of the bump facing the light must be brighter than the opposite side."""
    y, x = np.mgrid[0:64, 0:64]
    bump = np.exp(-((x - 32) ** 2 + (y - 32) ** 2) / (2 * 8.0 ** 2))
    rgb = np.full((64, 64, 3), 150, dtype=np.uint8)
    data = build_preview_data(rgb, bump, normal_map(bump, strength=4.0))
    light = light_direction(100, 0, 0, 0, 100)        # light from the right (+x)
    plain, mapped = compare(data, light)
    assert np.allclose(plain, plain[0, 0])            # plain: completely flat
    h, w = mapped.shape[:2]
    right = mapped[h // 2, int(w * 0.62), 0]          # right side of the bump (facing the light)
    left = mapped[h // 2, int(w * 0.38), 0]           # left side (in shadow)
    assert right > left + 0.1


# ---------------------------------------------------------------------- speed

def test_1024_speed():
    rgb = (RNG.random((1024, 1024, 3)) * 255).astype(np.uint8)
    t = time.perf_counter()
    h = height_map(rgb, tile=True)
    normal_map(h, tile=True)
    ambient_occlusion(h, tile=True)
    elapsed = time.perf_counter() - t
    print(f"    1024x1024 full pipeline: {elapsed:.2f} s")
    assert elapsed < 15.0


# -------------------------------------------------------------- simple runner

if __name__ == "__main__":
    tests = [(name, f) for name, f in sorted(globals().items()) if name.startswith("test_") and callable(f)]
    failed = 0
    for name, f in tests:
        try:
            f()
            print(f"PASS    {name}")
        except Exception as error:                    # noqa: BLE001
            failed += 1
            print(f"FAIL    {name}: {type(error).__name__} {error}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed.")
    sys.exit(1 if failed else 0)
