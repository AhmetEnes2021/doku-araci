"""Verification: compares the hand-written operations against OpenCV.

OpenCV is NOT used in the main code; it is used only here, to answer "is our
result correct?" with an independent source. If cv2 is not installed the file
does not fail, it reports "skipped".

Run (from the texture_tool_project folder):  python verify_opencv.py
Output: 1) accuracy table (largest difference), 2) speed table (our code vs cv2).

Padding note: NumPy's 'reflect' mode = OpenCV's BORDER_REFLECT_101 (mirrored
without repeating the edge pixel), 'wrap' mode = BORDER_WRAP.
"""

import sys
import time

import numpy as np

from texture_tool.operations import (convolve, equalize_histogram,
                                     gaussian_blur, gaussian_kernel_1d, sobel,
                                     to_grayscale)

try:
    import cv2
except ImportError:
    cv2 = None

RNG = np.random.default_rng(0)


def _image(size=256):
    return RNG.random((size, size)) * 255.0


# --------------------------------------------------------------------------
# Comparisons: each returns (name, largest_difference, tolerance, note)
# --------------------------------------------------------------------------

def compare_grayscale():
    rgb = (RNG.random((256, 256, 3)) * 255).astype(np.float32)
    ours = to_grayscale(rgb)
    # for float input OpenCV also uses 0.299R + 0.587G + 0.114B (in float32 precision)
    ocv = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float64)
    return "Grayscale", np.abs(ours - ocv).max(), 1e-3, "cvtColor RGB2GRAY (float32)"


def compare_convolution():
    g = _image()
    largest = 0.0
    for kernel in (np.ones((3, 3)) / 9, RNG.random((5, 3)), RNG.random((7, 7))):
        ours = convolve(g, kernel)
        ocv = cv2.filter2D(g, cv2.CV_64F, kernel, borderType=cv2.BORDER_REFLECT_101)
        largest = max(largest, np.abs(ours - ocv).max())
    return "Convolution (reflect)", largest, 1e-9, "filter2D, 3 different kernels"


def compare_convolution_wrap():
    g = _image()
    kernel = RNG.random((5, 5))
    ours = convolve(g, kernel, tile=True)
    # filter2D does not support BORDER_WRAP, so with OpenCV we wrap-pad first and
    # then filter without padding (the padded region is discarded).
    padded = cv2.copyMakeBorder(g, 2, 2, 2, 2, cv2.BORDER_WRAP)
    ocv = cv2.filter2D(padded, cv2.CV_64F, kernel)[2:-2, 2:-2]
    return "Convolution (wrap/tile)", np.abs(ours - ocv).max(), 1e-9, "copyMakeBorder WRAP + filter2D"


def compare_gaussian():
    g = _image()
    largest = 0.0
    for sigma in (1.0, 4.0, 12.0):
        ours = gaussian_blur(g, sigma)
        k = len(gaussian_kernel_1d(sigma))          # same kernel size: 2*ceil(3 sigma)+1
        ocv = cv2.GaussianBlur(g, (k, k), sigmaX=sigma, sigmaY=sigma,
                               borderType=cv2.BORDER_REFLECT_101)
        largest = max(largest, np.abs(ours - ocv).max())
    return "Gaussian blur", largest, 1e-9, "GaussianBlur, sigma 1 / 4 / 12"


def compare_sobel():
    g = _image()
    gx, gy = sobel(g)
    ocv_x = cv2.Sobel(g, cv2.CV_64F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    ocv_y = cv2.Sobel(g, cv2.CV_64F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    # In OpenCV y is positive downward; here it is positive upward (for OpenGL
    # normal maps). So our gy must equal -OpenCV gy.
    difference = max(np.abs(gx - ocv_x).max(), np.abs(gy - (-ocv_y)).max())
    return "Sobel (gx, gy)", difference, 1e-9, "Sobel ksize=3; our gy = -cv2 gy"


def compare_histogram():
    # A narrow-range (low-contrast) image: the case where equalization helps
    g = RNG.normal(120, 15, size=(256, 256)).clip(0, 255).astype(np.uint8)
    ours = np.round(equalize_histogram(g))
    ocv = cv2.equalizeHist(g).astype(np.float64)
    # Same formula; OpenCV keeps the scale factor in float32 and rounds, so a
    # difference of at most 1 gray level is possible.
    return "Histogram equalization", np.abs(ours - ocv).max(), 1.0, "equalizeHist (uint8, rounding difference <= 1)"


COMPARISONS = [compare_grayscale, compare_convolution, compare_convolution_wrap,
               compare_gaussian, compare_sobel, compare_histogram]


# --------------------------------------------------------------------------
# Speed measurement
# --------------------------------------------------------------------------

def time_it(function, repeat=3):
    """Run a function several times and return the shortest time (ms).
    The shortest time minimizes the effect of other work running in the background."""
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter()
        function()
        best = min(best, time.perf_counter() - t)
    return best * 1000.0


def speed_table(sizes=(512, 1024)):
    rows = []
    for size in sizes:
        g = RNG.random((size, size)) * 255.0
        g8 = g.astype(np.uint8)
        lighting_sigma = size / 16                    # the sigma used for lighting removal
        k4 = len(gaussian_kernel_1d(4.0))
        kb = len(gaussian_kernel_1d(lighting_sigma))
        cases = [
            ("Gaussian sigma=4",
             lambda: gaussian_blur(g, 4.0),
             lambda: cv2.GaussianBlur(g, (k4, k4), 4.0, borderType=cv2.BORDER_REFLECT_101)),
            (f"Gaussian sigma={lighting_sigma:g}",
             lambda: gaussian_blur(g, lighting_sigma),
             lambda: cv2.GaussianBlur(g, (kb, kb), lighting_sigma, borderType=cv2.BORDER_REFLECT_101)),
            ("Sobel (gx + gy)",
             lambda: sobel(g),
             lambda: (cv2.Sobel(g, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_64F, 0, 1, ksize=3))),
            ("Histogram equalization",
             lambda: equalize_histogram(g8),
             lambda: cv2.equalizeHist(g8)),
        ]
        for name, ours, ocv in cases:
            t_ours, t_ocv = time_it(ours), time_it(ocv)
            rows.append((f"{size}x{size}", name, t_ours, t_ocv, t_ours / max(t_ocv, 1e-6)))
    return rows


# --------------------------------------------------------------------------
# Tests (run like python test_operations.py; also work with pytest)
# --------------------------------------------------------------------------

def _make_test(comparison):
    def test():
        if cv2 is None:
            print("    (cv2 is not installed, skipped)")
            return
        name, difference, tolerance, _ = comparison()
        assert difference <= tolerance, f"{name}: difference {difference} > {tolerance}"
    return test


for _c in COMPARISONS:
    globals()["test_opencv_" + _c.__name__.replace("compare_", "")] = _make_test(_c)


# --------------------------------------------------------------------------

def main():
    if cv2 is None:
        print("OpenCV (cv2) is not installed; verification skipped. To install: pip install opencv-python")
        return 0

    print(f"Verification against OpenCV {cv2.__version__} (256x256 random images)\n")
    print(f"{'Operation':<26}{'Largest diff':>15}{'Tolerance':>11}   Result  Note")
    print("-" * 100)
    failed = 0
    for comparison in COMPARISONS:
        name, difference, tolerance, note = comparison()
        ok = difference <= tolerance
        failed += not ok
        print(f"{name:<26}{difference:>15.2e}{tolerance:>11.0e}   {'PASS' if ok else 'FAIL':<7} {note}")

    print("\nSpeed comparison (best of 3 runs, milliseconds)\n")
    print(f"{'Size':<11}{'Operation':<26}{'Our code':>11}{'OpenCV':>10}{'Ratio':>9}")
    print("-" * 67)
    for size, name, t_ours, t_ocv, ratio in speed_table():
        print(f"{size:<11}{name:<26}{t_ours:>9.1f} ms{t_ocv:>7.1f} ms{ratio:>8.2f}x")
    print("\nRatio = our time / OpenCV time (below 1 = ours is faster). OpenCV is C++")
    print("with SIMD; our code is NumPy. For a large sigma our blur uses the FFT, whose")
    print("cost does not grow with the kernel, so there it beats OpenCV's direct sum.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
