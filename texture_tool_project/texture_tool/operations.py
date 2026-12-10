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


def histogram(gray):
    """Count how many pixels have each brightness value from 0 to 255."""
    values = np.clip(np.round(gray), 0, 255).astype(np.int64)
    return np.bincount(values.ravel(), minlength=256)


def equalize_histogram(gray):
    """Equalize the histogram, because spreading brightness values that are
    squeezed into a narrow range over 0-255 makes height differences stand out.

    Method: the cumulative histogram (CDF) is used as a lookup table.
    new_value = (cdf[v] - cdf_min) / (total - cdf_min) * 255
    """
    values = np.clip(np.round(gray), 0, 255).astype(np.int64)
    cdf = np.cumsum(histogram(values))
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
    for i in range(kh):
        for j in range(kw):
            weight = kernel[i, j]
            if weight != 0.0:              # a zero-weight cell contributes nothing, skip it
                result += weight * padded[i:i + h, j:j + w]
            if progress is not None:
                progress((i * kw + j + 1) / (kh * kw))
    return result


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
    horizontal = convolve(image, g[np.newaxis, :], tile, first)    # 1 x k
    return convolve(horizontal, g[:, np.newaxis], tile, second)    # k x 1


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
    """
    return convolve(image, SOBEL_X, tile), convolve(image, SOBEL_Y, tile)
