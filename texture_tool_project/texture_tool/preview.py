"""Light preview with pygame: shows what the normal map does to the texture
while the light is moved with the mouse.

Keys: 1 = texture x lighting, 2 = normal map only, 3 = height map only,
4 = comparison (plain texture on the left, with normal + height on the right),
ESC = quit.
"""

import os

import numpy as np

from .maps import ambient_occlusion

MAIN_SIZE = 512        # longest side of the main area (pixels)
THUMB_SIZE = 150       # side of the small previews on the right
MARGIN = 12
LIGHT_Z = 0.6          # fixed height of the light (z > 0: the light is above the surface)
AMBIENT = 0.15         # so that shadowed areas do not go completely black
AO_STRENGTH = 0.6      # how much AO darkens in the comparison (0 = none, 1 = full)
COMPARE_MODE = 4


# --------------------------------------------------------------------------
# Pure NumPy computations (testable without pygame)
# --------------------------------------------------------------------------

def resize_nearest(array, new_h, new_w):
    """Resize an image with nearest-neighbor sampling.

    For every target row/column the matching source index is computed and the
    array is indexed with them in one go (no loop). Used only for display; the
    saved outputs keep their original size.
    """
    h, w = array.shape[:2]
    rows = (np.arange(new_h) * h / new_h).astype(np.int64)
    cols = (np.arange(new_w) * w / new_w).astype(np.int64)
    return array[rows][:, cols]


def decode_normal_map(normal_rgb):
    """Turn normal map colors back into unit vectors:
    n = color / 255 * 2 - 1, then normalized to length 1."""
    n = normal_rgb.astype(np.float64) / 255.0 * 2.0 - 1.0
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def light_direction(mouse_x, mouse_y, center_x, center_y, radius):
    """Compute a light direction vector from the mouse position.

    With the mouse at the center the light comes from straight above
    (0, 0, z). As the mouse moves away the x/y components grow and the light
    tilts toward horizontal. On screen y grows downward, so the sign of dy is
    flipped (in a normal map Y points up).
    """
    dx = (mouse_x - center_x) / radius
    dy = -(mouse_y - center_y) / radius
    v = np.array([dx, dy, LIGHT_Z], dtype=np.float64)
    return v / np.linalg.norm(v)


def shade(color_01, normals, light):
    """Apply Lambert lighting: brightness = max(0, n . L).

    normals (H, W, 3) @ light (3,) -> the dot product for every pixel is
    computed with a single matrix operation; there is no pixel loop.
    """
    lambert = np.clip(normals @ light, 0.0, None)
    brightness = AMBIENT + (1.0 - AMBIENT) * lambert
    return np.clip(color_01 * brightness[..., np.newaxis], 0.0, 1.0)


def compare(data, light):
    """Produce two images under the same light, because the contribution of the
    maps only becomes clear side by side.

    plain : every pixel's normal is taken as flat (0, 0, 1), as if there were
            no height or normal map. When the light moves, the whole texture
            brightens or darkens equally; there is no sense of relief.
    mapped: Lambert lighting with the normals from the normal map, plus the
            ambient occlusion (AO) derived from the height map to darken pits.
    """
    plain = shade(data["color"], data["flat_normals"], light)
    ao_factor = 1.0 - AO_STRENGTH * (1.0 - data["ao"])
    mapped = shade(data["color"], data["normals"], light) * ao_factor[..., np.newaxis]
    return plain, mapped


def build_preview_data(rgb, height, normal_rgb):
    """Prepare once the arrays that are reused in every preview frame
    (texture, normals and height scaled down to display size)."""
    h, w = height.shape
    scale = MAIN_SIZE / max(h, w)
    dh, dw = max(1, round(h * scale)), max(1, round(w * scale))

    rgb = np.asarray(rgb)
    if rgb.ndim == 2:
        rgb = np.stack([rgb] * 3, axis=-1)
    height_rgb = np.stack([(height * 255).astype(np.uint8)] * 3, axis=-1)
    flat_normals = np.zeros((dh, dw, 3))
    flat_normals[..., 2] = 1.0
    return {
        "size": (dw, dh),
        "color": resize_nearest(rgb[..., :3], dh, dw).astype(np.float64) / 255.0,
        "normals": decode_normal_map(resize_nearest(normal_rgb, dh, dw)),
        "flat_normals": flat_normals,
        "ao": resize_nearest(ambient_occlusion(height), dh, dw),
        "original_rgb": rgb[..., :3].astype(np.uint8),
        "normal_rgb": normal_rgb,
        "height_rgb": height_rgb,
    }


# --------------------------------------------------------------------------
# pygame part
# --------------------------------------------------------------------------

def _surface(pygame, rgb_uint8):
    """Turn a NumPy (H, W, 3) array into a pygame surface (pygame expects (W, H, 3))."""
    return pygame.surfarray.make_surface(np.ascontiguousarray(rgb_uint8.transpose(1, 0, 2)))


def main_area_width(data, mode):
    """Width of the main area: in comparison mode two images sit side by side."""
    dw = data["size"][0]
    return 2 * dw + MARGIN if mode == COMPARE_MODE else dw


def window_size(data, mode=1):
    dh = data["size"][1]
    width = MARGIN * 3 + main_area_width(data, mode) + THUMB_SIZE
    height = max(dh, 3 * (THUMB_SIZE + 22)) + MARGIN * 2 + 24
    return width, height


def _label(pygame, screen, font, text, x, y):
    """Draw a small label with a dark background on top of an image so it stays readable."""
    rendered = font.render(text, True, (255, 255, 255))
    background = pygame.Surface((rendered.get_width() + 10, rendered.get_height() + 6))
    background.set_alpha(170)
    background.fill((0, 0, 0))
    screen.blit(background, (x, y))
    screen.blit(rendered, (x + 5, y + 3))


def make_thumbnails(pygame, data):
    """Build once the three small preview surfaces of the right panel."""
    thumbnails = []
    for name, key in (("Original", "original_rgb"), ("Height", "height_rgb"),
                      ("Normal", "normal_rgb")):
        surface = pygame.transform.smoothscale(_surface(pygame, data[key]),
                                               (THUMB_SIZE, THUMB_SIZE))
        thumbnails.append((name, surface))
    return thumbnails


def draw_frame(pygame, screen, data, thumbnails, font, mode, mouse):
    """Draw a single frame. In modes 1 and 4 the light is computed from the mouse position."""
    dw, dh = data["size"]
    main_x, main_y = MARGIN, MARGIN
    main_width = main_area_width(data, mode)
    screen.fill((30, 30, 34))

    # The light is centered on the main area; in comparison mode, between the two images.
    light = light_direction(mouse[0], mouse[1], main_x + main_width / 2, main_y + dh / 2,
                            max(dw, dh) / 2)
    light_text = f"light=({light[0]:+.2f}, {light[1]:+.2f}, {light[2]:+.2f})"

    if mode == COMPARE_MODE:
        plain, mapped = compare(data, light)
        right_x = main_x + dw + MARGIN
        screen.blit(_surface(pygame, (plain * 255).astype(np.uint8)), (main_x, main_y))
        screen.blit(_surface(pygame, (mapped * 255).astype(np.uint8)), (right_x, main_y))
        _label(pygame, screen, font, "Plain texture (no maps)", main_x + 6, main_y + 6)
        _label(pygame, screen, font, "With normal + height (AO)", right_x + 6, main_y + 6)
        title = f"4: Comparison   {light_text}"
    elif mode == 1:
        image = (shade(data["color"], data["normals"], light) * 255).astype(np.uint8)
        screen.blit(_surface(pygame, image), (main_x, main_y))
        title = f"1: Texture x lighting   {light_text}"
    else:
        key = "normal_rgb" if mode == 2 else "height_rgb"
        main = pygame.transform.smoothscale(_surface(pygame, data[key]), (dw, dh))
        screen.blit(main, (main_x, main_y))
        title = "2: Normal map only" if mode == 2 else "3: Height map only"

    panel_x = main_x + main_width + MARGIN
    y = MARGIN
    for name, surface in thumbnails:
        screen.blit(font.render(name, True, (220, 220, 220)), (panel_x, y))
        screen.blit(surface, (panel_x, y + 18))
        y += THUMB_SIZE + 22

    bottom = screen.get_height() - 22
    screen.blit(font.render(title + "     [1/2/3/4 mode, ESC quit]", True,
                            (240, 240, 160)), (MARGIN, bottom))


def run_preview(rgb, height, normal_rgb, max_frames=None):
    """Open the preview window. Returns 0 on success, 1 if it cannot be opened.

    max_frames: for testing; if given, that many frames are drawn and the
    window closes by itself. Where there is no display (e.g. a remote server)
    the window cannot be opened; the program then does not crash, it prints a
    clear message and exits.
    """
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        import pygame
    except ImportError:
        print("The preview needs pygame (pip install -r requirements.txt).")
        return 1

    data = build_preview_data(rgb, height, normal_rgb)
    try:
        pygame.init()
        screen = pygame.display.set_mode(window_size(data))
        pygame.display.set_caption("Texture tool - light preview")
        font = pygame.font.Font(None, 20)
    except pygame.error as error:
        print(f"The preview window could not be opened: {error}")
        print("There may be no display in this environment; the maps were saved anyway.")
        pygame.quit()
        return 1

    thumbnails = make_thumbnails(pygame, data)
    mode_keys = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: COMPARE_MODE}
    clock = pygame.time.Clock()
    mode, frame = 1, 0
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in mode_keys:
                    new_mode = mode_keys[event.key]
                    # The window width changes when entering or leaving comparison mode.
                    if (new_mode == COMPARE_MODE) != (mode == COMPARE_MODE):
                        screen = pygame.display.set_mode(window_size(data, new_mode))
                    mode = new_mode

        draw_frame(pygame, screen, data, thumbnails, font, mode, pygame.mouse.get_pos())
        pygame.display.flip()
        clock.tick(60)

        frame += 1
        if max_frames is not None and frame >= max_frames:
            running = False

    pygame.quit()
    return 0
