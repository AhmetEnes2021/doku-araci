"""Basic image processing steps, all written by hand with NumPy.

No ready-made image processing function (cv2, scipy, skimage) is used in this
file. Every function takes an array and returns a new array (the input is not
modified).
"""

import numpy as np


# --------------------------------------------------------------------------
# Grayscale and histogram
# --------------------------------------------------------------------------

def to_grayscale(rgb):
    """Convert an RGB image to a single gray channel.

    The weights (0.299, 0.587, 0.114) come from the sensitivity of the human
    eye: it is most sensitive to green and least to blue. The output is float
    in the 0-255 range.
    """
    rgb = np.asarray(rgb, dtype=np.float64)
    if rgb.ndim == 2:                      # already gray
        return rgb.copy()
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]   # an alpha channel, if any, is ignored
    return 0.299 * r + 0.587 * g + 0.114 * b


def _gray_levels(gray):
    """Round brightness values to whole levels 0-255 (as uint8, so that the
    later counting and table lookup work on 1-byte values). A uint8 image is
    already in this form and is used as it is, without rounding."""
    gray = np.asarray(gray)
    if gray.dtype == np.uint8:
        return gray
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def histogram(gray):
    """Count how many pixels have each brightness value from 0 to 255."""
    return np.bincount(_gray_levels(gray).ravel(), minlength=256)


def equalize_histogram(gray):
    """Equalize the histogram, because spreading brightness values that are
    squeezed into a narrow range over 0-255 makes height differences stand out.

    Method: the cumulative histogram (CDF) is used as a lookup table.
    new_value = (cdf[v] - cdf_min) / (total - cdf_min) * 255
    """
    values = _gray_levels(gray)            # rounded only once
    cdf = np.cumsum(np.bincount(values.ravel(), minlength=256))
    cdf_min = cdf[cdf > 0][0]              # cumulative count of the first non-empty bin
    total = values.size
    if total == cdf_min:                   # every pixel is the same: nothing to equalize
        return values.astype(np.float64)
    table = (cdf - cdf_min) / (total - cdf_min) * 255.0
    return np.clip(table, 0, 255)[values]


def normalize_01(array):
    """Scale an array so that its smallest value is 0 and its largest is 1.

    A constant array returns zeros, to avoid dividing by zero.
    """
    array = np.asarray(array, dtype=np.float64)
    lowest, highest = array.min(), array.max()
    if highest - lowest < 1e-12:
        return np.zeros_like(array)
    return (array - lowest) / (highest - lowest)


# --------------------------------------------------------------------------
# Convolution
# --------------------------------------------------------------------------

def pad_edges(image, pad_y, pad_x, tile=False):
    """Pad the borders of an image, because the kernel reaches outside the
    image at edge pixels.

    tile=False -> 'reflect': the border is mirrored (looks natural).
    tile=True  -> 'wrap'   : what runs past the right edge comes from the left,
                             so no seam shows when the texture is repeated.
    """
    mode = "wrap" if tile else "reflect"
    return np.pad(image, ((pad_y, pad_y), (pad_x, pad_x)), mode=mode)


def convolve(image, kernel, tile=False, progress=None):
    """2D convolution computed as a "sum of shifted arrays".

    Instead of visiting pixels one by one, for every kernel cell a shifted copy
    of the image is multiplied by that cell's weight and added up:
        result = sum_{i,j} kernel[i, j] * padded[i : i+h, j : j+w]
    The loop runs over the kernel cells only (9 iterations for 3x3) and each
    iteration is a single NumPy operation on the whole image, so it is fast.

    Note: the kernel is not flipped (mathematically this is correlation;
    OpenCV filter2D works the same way). It makes no difference for the
    symmetric Gaussian and box kernels; the Sobel kernels are written for this
    definition.

    progress: optional function called with the finished fraction (0-1) after
    every kernel cell; used by the interface to show a percentage. It does not
    change the result.
    """
    image = np.asarray(image, dtype=np.float64)
    kernel = np.asarray(kernel, dtype=np.float64)
    kh, kw = kernel.shape
    if kh % 2 == 0 or kw % 2 == 0:
        raise ValueError("Kernel dimensions must be odd (so that there is a center pixel).")

    h, w = image.shape
    padded = pad_edges(image, kh // 2, kw // 2, tile)
    result = np.zeros((h, w), dtype=np.float64)
    term = np.empty((h, w), dtype=np.float64)     # reused for every cell (no new array per step)
    for i in range(kh):
        for j in range(kw):
            weight = kernel[i, j]
            if weight != 0.0:              # a zero-weight cell contributes nothing, skip it
                np.multiply(padded[i:i + h, j:j + w], weight, out=term)
                result += term
            if progress is not None:
                progress((i * kw + j + 1) / (kh * kw))
    return result


# --------------------------------------------------------------------------
# 1D filtering along one axis (used by the Gaussian blur)
# --------------------------------------------------------------------------

# Below this kernel length the direct sum is used, from it on the FFT. Measured
# on a 1024x1024 image: around this length both take about the same time
# (the FFT is faster along rows, the direct sum along columns).
FFT_MIN_KERNEL = 31


def _pad_axis(image, radius, axis, tile):
    """Pad only along one axis (axis=1: left/right, axis=0: top/bottom)."""
    return pad_edges(image, radius if axis == 0 else 0, radius if axis == 1 else 0, tile)


def _shifted(padded, start, length, axis):
    """The window padded[start : start+length] along the given axis."""
    return padded[:, start:start + length] if axis == 1 else padded[start:start + length, :]


def _filter_symmetric_direct(image, g, axis, tile, progress):
    """1D filtering with a symmetric kernel (g[r-d] == g[r+d]) as a sum of
    shifted arrays. The two cells at the same distance d from the center have
    the same weight, so their pixels are first added and multiplied only once:
        result = g[r] * center + sum_d g[r-d] * (left_d + right_d)
    This halves the number of multiplications."""
    r = len(g) // 2
    n = image.shape[axis]
    padded = _pad_axis(image, r, axis, tile)
    result = _shifted(padded, r, n, axis) * g[r]
    pair = np.empty_like(result)
    for d in range(1, r + 1):
        np.add(_shifted(padded, r - d, n, axis), _shifted(padded, r + d, n, axis), out=pair)
        pair *= g[r - d]
        result += pair
        if progress is not None:
            progress(d / r)
    return result


def _fast_fft_length(n):
    """The smallest length >= n whose only prime factors are 2, 3 and 5; the
    FFT is much faster for such lengths than for, e.g., a prime length."""
    best = 1 << max(0, int(n - 1).bit_length())   # power of two: always valid
    p5 = 1
    while p5 < best:
        p35 = p5
        while p35 < best:
            m = p35
            while m < n:
                m *= 2
            best = min(best, m)
            p35 *= 3
        p5 *= 5
    return best


def _filter_fft(image, g, axis, tile, progress):
    """1D filtering through the Fourier transform (convolution theorem):
    convolution in the image becomes element-wise multiplication of the
    spectra. Its cost hardly depends on the kernel length, so it is much faster
    than the direct sum for a wide kernel (large sigma).

    The padded rows are transformed with a length L >= padded length, so the
    circular wrap-around of the FFT only touches the discarded border and the
    kept part is exactly the ordinary (linear) convolution. The kernel is
    symmetric, so convolution and correlation are the same here."""
    r = len(g) // 2
    n = image.shape[axis]
    padded = _pad_axis(image, r, axis, tile)
    length = _fast_fft_length(padded.shape[axis])
    spectrum = np.fft.rfft(padded, length, axis=axis)
    if progress is not None:
        progress(0.5)
    kernel_spectrum = np.fft.rfft(g, length)
    if axis == 0:
        kernel_spectrum = kernel_spectrum[:, np.newaxis]
    spectrum *= kernel_spectrum
    full = np.fft.irfft(spectrum, length, axis=axis)
    # output pixel x is at index x + 2r of the full convolution
    result = np.ascontiguousarray(_shifted(full, 2 * r, n, axis))
    if progress is not None:
        progress(1.0)
    return result


def filter_symmetric_1d(image, g, axis, tile=False, progress=None):
    """Filter an image along one axis with a symmetric 1D kernel, choosing the
    faster method: the direct sum for a short kernel, the FFT for a long one.
    Both give the same result (difference ~1e-13)."""
    if len(g) >= FFT_MIN_KERNEL:
        return _filter_fft(image, g, axis, tile, progress)
    return _filter_symmetric_direct(image, g, axis, tile, progress)


# --------------------------------------------------------------------------
# Gaussian blur
# --------------------------------------------------------------------------

def gaussian_kernel_1d(sigma):
    """Build a 1D Gaussian kernel: g(x) = exp(-x^2 / (2 sigma^2)).

    The radius is 3*sigma, because 99.7% of the curve lies in that range. The
    kernel is divided by its sum so that blurring does not change the average
    brightness of the image.
    """
    radius = max(1, int(np.ceil(3 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    g = np.exp(-(x ** 2) / (2 * sigma ** 2))
    return g / g.sum()


def gaussian_kernel_2d(sigma):
    """Build a 2D Gaussian kernel: the outer product of the 1D kernel with itself."""
    g = gaussian_kernel_1d(sigma)
    return np.outer(g, g)


def gaussian_blur(image, sigma, tile=False, progress=None):
    """Blur an image with a Gaussian.

    The 2D Gaussian is a "separable" kernel: applying the 1D kernel to the rows
    (1 x k) and then to the columns (k x 1) gives the same result as the k x k
    kernel with 2*k operations instead of k*k. For a large sigma this is a huge
    speed difference.

    progress: optional function called with the finished fraction (0-1); the
    row pass is the first half, the column pass the second half.
    """
    image = np.asarray(image, dtype=np.float64)
    if sigma <= 0:
        if progress is not None:
            progress(1.0)
        return image.copy()
    g = gaussian_kernel_1d(sigma)
    first = second = None
    if progress is not None:
        first, second = (lambda f: progress(0.5 * f)), (lambda f: progress(0.5 + 0.5 * f))
    horizontal = filter_symmetric_1d(image, g, 1, tile, first)       # rows (1 x k)
    return filter_symmetric_1d(horizontal, g, 0, tile, second)       # columns (k x 1)


def high_pass(image, sigma, tile=False, progress=None):
    """Remove large-scale brightness changes (lighting, shadow gradient) and
    keep the small-scale texture.

    The wide blur is the "slowly varying light". Subtracting it from the image
    leaves the texture; the original mean is then added back to re-center the
    values. (progress: see gaussian_blur.)
    """
    image = np.asarray(image, dtype=np.float64)
    return image - gaussian_blur(image, sigma, tile, progress) + image.mean()


# --------------------------------------------------------------------------
# Sobel
# --------------------------------------------------------------------------

# gx = right - left  (x grows to the right)
SOBEL_X = np.array([[-1, 0, 1],
                    [-2, 0, 2],
                    [-1, 0, 1]], dtype=np.float64)

# gy = top - bottom  (y grows UPWARD). In an image the row index grows
# downward, but in OpenGL/Unity normal maps the Y axis points up, so the top
# row is taken as positive.
SOBEL_Y = np.array([[ 1,  2,  1],
                    [ 0,  0,  0],
                    [-1, -2, -1]], dtype=np.float64)


def sobel(image, tile=False):
    """Compute the horizontal (gx) and vertical (gy) derivative at every pixel.

    The Sobel kernel combines a difference (derivative) with a small smoothing
    (1-2-1) in the perpendicular direction, so it is more robust to noise than
    a plain difference.

    Both kernels are separable: SOBEL_X = [1, 2, 1] (column) x [-1, 0, 1] (row)
    and SOBEL_Y = [1, 0, -1] (column) x [1, 2, 1] (row). So instead of 9
    multiplications per pixel and kernel, it is computed as one smoothing and
    one difference, from a single padded copy. The result is exactly the same
    as convolve(image, SOBEL_X / SOBEL_Y).
    """
    image = np.asarray(image, dtype=np.float64)
    h, w = image.shape
    p = pad_edges(image, 1, 1, tile)
    top, middle, bottom = p[0:h], p[1:h + 1], p[2:h + 2]          # rows above / at / below

    smooth_vertical = top + bottom                                 # [1, 2, 1] down the column
    smooth_vertical += 2.0 * middle
    gx = smooth_vertical[:, 2:] - smooth_vertical[:, :w]           # right - left

    difference_vertical = top - bottom                             # [1, 0, -1]: top - bottom
    gy = difference_vertical[:, :w] + difference_vertical[:, 2:]   # [1, 2, 1] along the row
    gy += 2.0 * difference_vertical[:, 1:w + 1]
    return gx, gy
