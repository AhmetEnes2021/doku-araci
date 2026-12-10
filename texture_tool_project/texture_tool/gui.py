"""Tabbed desktop interface: every feature of the tool in one window.

Run (from the texture_tool_project folder):  python -m texture_tool.gui
Optional:  python -m texture_tool.gui --lang en   (or tr; default: system language)

The interface is written with tkinter (it ships with Python, no extra
dependency). NO image processing is done here: all computation is done by the
same functions in maps.py / operations.py / preview.py, the interface only
shows the results. Long jobs (generating maps, tests, verification) run in a
background thread so the window does not freeze; results are handed to the
main loop through a queue.

The interface language (English / Turkish) can be changed while the program is
running. All visible texts come from i18n.py; when the language changes the
tabs are rebuilt and the current image, results and settings are kept.
"""

import argparse
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from .__main__ import save_maps
from .i18n import LANGUAGES, system_language, translate, translate_data
from .maps import (ambient_occlusion, default_lighting_sigma, height_map_steps,
                   normal_map)
from .operations import FFT_MIN_KERNEL, gaussian_kernel_1d, histogram, sobel
from .preview import build_preview_data, compare, light_direction, shade

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_TEXTURE = os.path.join(PROJECT_FOLDER, "examples", "stone.png")
CARD_SIZE = 215            # side of the images in the Pipeline Steps tab
MAP_SIZE = 330             # side of the images in the Maps tab
MARGIN = 12
PREVIEW_TAB = 2            # index of the Light Preview tab
STEPS_TAB = 1              # index of the Pipeline Steps tab
TEST_SUMMARY = re.compile(r"(\d+)/(\d+) tests passed")


# --------------------------------------------------------------------------
# Small helpers (array -> image that can be shown on screen)
# --------------------------------------------------------------------------

def pil_image(array):
    """Convert a NumPy array to a Pillow image: 0-1 float -> gray, uint8 -> as it is."""
    array = np.asarray(array)
    if array.dtype != np.uint8:
        array = (np.clip(array, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(array)


def fit(image, width, height):
    """Fit an image into a box while keeping its aspect ratio (for display only)."""
    scale = min(width / image.width, height / image.height)
    new_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    method = Image.LANCZOS if scale < 1 else Image.NEAREST
    return image.resize(new_size, method)


def gradient_image(g):
    """Make Sobel output displayable: 0 -> middle gray, + light, - dark."""
    largest = max(np.abs(g).max(), 1e-12)
    return 0.5 + g / (2 * largest)


def blur_cost(sigma):
    """Relative cost of a separable Gaussian blur, in two passes (rows and
    columns). A short kernel is summed directly: one step per symmetric cell
    pair (radius steps). A long kernel goes through the FFT, whose cost does not
    depend on its length (FFT_PASS_COST, measured). The time of the whole
    pipeline is dominated by these blurs, so this is what the progress
    percentage counts."""
    k = len(gaussian_kernel_1d(sigma))
    per_pass = k // 2 if k < FFT_MIN_KERNEL else FFT_PASS_COST
    return 2 * per_pass


# Cost of one FFT pass, in the same unit (one direct pair step).
FFT_PASS_COST = 10


# Relative cost of the other stages, in the same unit as blur_cost (measured:
# building the preview data takes about as long as 140 direct pair steps).
FIXED_COSTS = {"gray": 10, "equalize": 10, "normal": 56, "sobel": 20, "preview": 140}


def progress_plan(p, shape):
    """The stages of map generation in the order they run, each with its
    translation key, the values for the text and its relative cost."""
    stages = [("stage_gray", {}, FIXED_COSTS["gray"])]
    if p["remove_lighting"]:
        sigma = p["lighting_sigma"] or default_lighting_sigma(shape)
        stages.append(("stage_lighting", {}, blur_cost(sigma)))
    stages.append(("stage_equalize", {}, FIXED_COSTS["equalize"]))
    for sigma in p["sigmas"]:
        stages.append(("stage_scale", {"sigma": f"{sigma:g}"}, blur_cost(sigma)))
    stages.append(("stage_normal", {}, FIXED_COSTS["normal"]))
    stages.append(("stage_ao", {}, blur_cost(p["ao_sigma"])))
    stages.append(("stage_sobel", {}, FIXED_COSTS["sobel"]))
    preview_cost = FIXED_COSTS["preview"] + (FIXED_COSTS["normal"] if p["flip_y"] else 0)
    stages.append(("stage_preview", {}, preview_cost))
    return stages


def show_on_label(label, image):
    """Show an image in a Label. If no reference to the PhotoImage is kept,
    Python deletes it and the image disappears; so we store it on the label."""
    photo = ImageTk.PhotoImage(image)
    label.configure(image=photo, text="")
    label.photo = photo


def scrollable_frame(parent):
    """Return a frame with a vertical scrollbar: (outer frame, inner frame, canvas)."""
    outer = ttk.Frame(parent)
    canvas = tk.Canvas(outer, highlightthickness=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = ttk.Frame(canvas)
    inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side="left", fill="both", expand=True)
    bar.pack(side="right", fill="y")
    return outer, inner, canvas


# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------

class App:
    def __init__(self, root, language=None):
        self.root = root
        self.language = language if language in LANGUAGES else system_language()
        # The window must not be larger than the screen (for small laptop screens)
        width = min(1340, root.winfo_screenwidth() - 40)
        height = min(880, root.winfo_screenheight() - 80)
        root.geometry(f"{width}x{height}+10+10")
        root.minsize(1100, 720)

        self.queue = queue.Queue()
        self.input_path = None
        self.rgb = None
        self.result = None           # the most recently generated maps (dict)
        self.preview = None          # arrays prepared for the light preview
        self.mouse = (0, 0)
        self.draw_pending = False
        self.busy = set()            # names of the background jobs that are running
        self.test_lines = []         # output of the last test run
        self.accuracy_rows = []      # results of the last OpenCV verification
        self.speed_rows = []
        self.notebook = None

        style = ttk.Style()
        style.configure("Heading.TLabel", font=("Segoe UI", 10, "bold"))
        style.configure("Big.TButton", font=("Segoe UI", 10, "bold"))
        style.configure("Overlay.TFrame", background="#ffffff")
        style.configure("Overlay.TLabel", background="#ffffff")
        style.configure("OverlayTitle.TLabel", background="#ffffff", font=("Segoe UI", 14, "bold"))
        style.configure("OverlayPercent.TLabel", background="#ffffff", font=("Segoe UI", 22, "bold"),
                        foreground="#3b6ea5")

        # Settings live in tk variables that are created once, so they survive
        # a language change (the widgets are rebuilt, the variables are not).
        self.strength = tk.DoubleVar(value=2.0)
        self.invert = tk.BooleanVar(value=False)
        self.tile = tk.BooleanVar(value=False)
        self.flip_y = tk.BooleanVar(value=False)
        self.remove_lighting = tk.BooleanVar(value=True)
        self.lighting_sigma = tk.StringVar(value="")
        self.sigmas = tk.StringVar(value="1 4 12")
        self.weights = tk.StringVar(value="0.5 0.3 0.2")
        self.ao_sigma = tk.DoubleVar(value=8.0)
        self.save_ao = tk.BooleanVar(value=True)
        self.mode = tk.IntVar(value=4)
        self.tiling_map = tk.StringVar(value="normal")
        self.tiling_repeat = tk.IntVar(value=3)
        self.light_text = tk.StringVar(value="")

        # Texts that change while the program runs (status bar, summaries).
        # We remember which message each one shows, so it can be shown again
        # in the other language after a language change.
        self.texts = {name: tk.StringVar() for name in
                      ("status", "input", "time", "tests", "verify", "tiling",
                       "stage", "percent")}
        self.messages = {}
        self.set_text("status", "status_ready")
        self.set_text("input", "no_image")
        self.set_text("time", None)
        self.set_text("tests", "tests_intro")
        self.set_text("verify", "verify_intro")
        self.set_text("tiling", None)
        self.set_text("stage", None)
        self.set_text("percent", None)
        self.progress_value = tk.DoubleVar(value=0.0)

        top = ttk.Frame(root)
        top.pack(fill="x", padx=6, pady=(6, 0))
        self.language_box = ttk.Combobox(top, state="readonly", width=10,
                                         values=list(LANGUAGES.values()))
        self.language_box.set(LANGUAGES[self.language])
        self.language_box.pack(side="right")
        self.language_box.bind("<<ComboboxSelected>>", self._language_selected)
        self.language_label = ttk.Label(top)
        self.language_label.pack(side="right", padx=(0, 6))

        ttk.Label(root, textvariable=self.texts["status"], anchor="w",
                  relief="sunken").pack(fill="x", side="bottom")
        self.body = ttk.Frame(root)
        self.body.pack(fill="both", expand=True, padx=6, pady=6)
        self._build_progress_overlay()
        self.build_tabs()

        root.bind("<Key>", self._on_key)
        root.bind_all("<MouseWheel>", self._on_wheel)
        root.after(50, self._process_queue)
        if os.path.isfile(SAMPLE_TEXTURE):
            self.load_input(SAMPLE_TEXTURE)
            self.generate()

    # ------------------------------------------------------------------ language

    def t(self, key, **values):
        """Interface text for a key in the current language."""
        return translate(self.language, key, **values)

    def set_text(self, name, key, /, **values):
        """Show a message in one of the changing texts and remember it. `values`
        may contain functions; they are called when the text is produced, for
        parts that must be translated too. (The "/" makes name and key
        positional-only, so a value may itself be called "name".)"""
        self.messages[name] = (key, values)
        self._show_text(name)

    def _show_text(self, name):
        key, values = self.messages[name]
        if key is None:
            self.texts[name].set("")
            return
        resolved = {k: v() if callable(v) else v for k, v in values.items()}
        self.texts[name].set(self.t(key, **resolved))

    def _language_selected(self, _event=None):
        chosen = self.language_box.get()
        language = next(code for code, name in LANGUAGES.items() if name == chosen)
        self.language_box.selection_clear()
        if language != self.language:
            self.language = language
            self.build_tabs()

    def build_tabs(self):
        """Build (or rebuild, after a language change) all tabs in the current
        language and put the existing image, results and outputs back."""
        selected = self.notebook.index("current") if self.notebook is not None else 0
        if self.notebook is not None:
            self.notebook.destroy()
        self.root.title(self.t("title"))
        self.language_label.configure(text=self.t("language_label"))
        self.progress_title.configure(text=self.t("progress_title"))

        self.notebook = ttk.Notebook(self.body)
        self.notebook.pack(fill="both", expand=True)
        self._maps_tab()
        self._steps_tab()
        self._preview_tab()
        self._tiling_tab()
        self._tests_tab()
        self._verify_tab()
        self._unity_tab()
        self.notebook.select(selected)

        for name in self.texts:
            self._show_text(name)
        if self.rgb is not None:
            self._show_input()
        if self.result is not None:
            self._show_result()
        else:
            self.draw_preview()
        for line in self.test_lines:
            self._insert_test_line(line)
        self._fill_accuracy_table()
        self._fill_speed_table()
        self._update_buttons()
        if "generate" in self.busy:
            self.progress_overlay.lift()            # the new tabs must not cover it

    def _update_buttons(self):
        """A button is disabled while its own job is running."""
        for button, job in ((self.generate_button, "generate"), (self.test_button, "tests"),
                            (self.verify_button, "verify")):
            button.configure(state="disabled" if job in self.busy else "normal")

    # ----------------------------------------------------------- background jobs

    def in_background(self, job, work, when_done):
        """Run `work` in a separate thread; when it finishes, put the result in
        the queue. tkinter windows can only be changed from the main thread, so
        `when_done` is always called in the main loop (inside _process_queue)."""
        self.busy.add(job)
        self._update_buttons()

        def run():
            try:
                self.queue.put((job, when_done, work()))
            except Exception as error:               # noqa: BLE001
                self.queue.put((job, self._show_error, error))
        threading.Thread(target=run, daemon=True).start()

    def _process_queue(self):
        try:
            while True:
                job, function, value = self.queue.get_nowait()
                if job is not None:                  # None = progress message, job still running
                    self.busy.discard(job)
                    self._update_buttons()
                function(value)
        except queue.Empty:
            pass
        self.root.after(50, self._process_queue)

    def _show_error(self, error):
        self._hide_progress()
        self.set_text("status", "status_error", error=str(error))
        messagebox.showerror(self.t("error_title"), str(error))

    def _on_key(self, event):
        """In the Light Preview tab the keys 1-4 change the mode."""
        if (self.notebook.index("current") == PREVIEW_TAB and event.char
                and event.char in "1234"):
            self.mode.set(int(event.char))
            self.draw_preview()

    def _on_wheel(self, event):
        if self.notebook.index("current") == STEPS_TAB:      # only Pipeline Steps scrolls
            self.steps_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _add_tab(self, key, padding=MARGIN):
        tab = ttk.Frame(self.notebook, padding=padding)
        self.notebook.add(tab, text=f"  {self.t(key)}  ")
        return tab

    # ==================================================================== 1. Maps

    def _maps_tab(self):
        tab = self._add_tab("tab_maps")

        left = ttk.Frame(tab)
        left.pack(side="left", fill="y", padx=(0, MARGIN))

        ttk.Label(left, text=self.t("input_image"), style="Heading.TLabel").pack(anchor="w")
        buttons = ttk.Frame(left)
        buttons.pack(fill="x", pady=4)
        ttk.Button(buttons, text=self.t("choose_image"), command=self.choose_image).pack(side="left")
        ttk.Button(buttons, text=self.t("sample_stone"),
                   command=lambda: self.load_input(SAMPLE_TEXTURE)).pack(side="left", padx=4)
        ttk.Label(left, textvariable=self.texts["input"], wraplength=280,
                  foreground="#555").pack(anchor="w")

        p = ttk.LabelFrame(left, text=self.t("parameters"), padding=8)
        p.pack(fill="x", pady=10)
        rows = [
            ("normal_strength", ttk.Spinbox(p, from_=0.1, to=20, increment=0.5, width=8,
                                            textvariable=self.strength)),
            ("lighting_sigma", ttk.Entry(p, width=10, textvariable=self.lighting_sigma)),
            ("scale_sigmas", ttk.Entry(p, width=14, textvariable=self.sigmas)),
            ("scale_weights", ttk.Entry(p, width=14, textvariable=self.weights)),
            ("ao_sigma", ttk.Spinbox(p, from_=1, to=64, increment=1, width=8,
                                     textvariable=self.ao_sigma)),
        ]
        for i, (key, box) in enumerate(rows):
            ttk.Label(p, text=self.t(key)).grid(row=i, column=0, sticky="w", pady=3)
            box.grid(row=i, column=1, sticky="w", padx=6)
        options = [
            (self.remove_lighting, "opt_remove_lighting"),
            (self.tile, "opt_tile"),
            (self.invert, "opt_invert"),
            (self.flip_y, "opt_flip_y"),
            (self.save_ao, "opt_save_ao"),
        ]
        for j, (variable, key) in enumerate(options, start=len(rows)):
            ttk.Checkbutton(p, text=self.t(key), variable=variable).grid(
                row=j, column=0, columnspan=2, sticky="w", pady=1)

        self.generate_button = ttk.Button(left, text=self.t("generate"), style="Big.TButton",
                                          command=self.generate)
        self.generate_button.pack(fill="x", ipady=4)
        ttk.Button(left, text=self.t("save_to_folder"), command=self.save).pack(fill="x", pady=6)
        ttk.Label(left, textvariable=self.texts["time"], foreground="#555",
                  wraplength=280).pack(anchor="w")
        ttk.Label(left, wraplength=280, foreground="#555",
                  text=self.t("unity_hint")).pack(anchor="w", pady=(12, 0))

        right = ttk.Frame(tab)
        right.pack(side="left", fill="both", expand=True)
        self.map_labels = {}
        for i, name in enumerate(("original", "height", "normal", "ao")):
            box = ttk.Frame(right)
            box.grid(row=i // 2, column=i % 2, padx=8, pady=4, sticky="n")
            ttk.Label(box, text=self.t("map_" + name), style="Heading.TLabel").pack(anchor="w")
            label = ttk.Label(box, text="—", width=40, anchor="center")
            label.pack()
            self.map_labels[name] = label

    def choose_image(self):
        path = filedialog.askopenfilename(
            title=self.t("dlg_choose_image"), initialdir=os.path.join(PROJECT_FOLDER, "examples"),
            filetypes=[(self.t("filetype_images"), "*.png *.jpg *.jpeg *.bmp *.tga *.tif *.tiff"),
                       (self.t("filetype_all"), "*.*")])
        if path:
            self.load_input(path)
            self.generate()

    def load_input(self, path):
        try:
            self.rgb = np.asarray(Image.open(path).convert("RGB"))
        except OSError as error:
            messagebox.showerror(self.t("err_open_image"), str(error))
            return
        self.input_path = path
        h, w = self.rgb.shape[:2]
        self.set_text("input", "input_info", name=os.path.basename(path), w=w, h=h)
        self._show_input()

    def _show_input(self):
        show_on_label(self.map_labels["original"],
                      fit(Image.fromarray(self.rgb), MAP_SIZE, MAP_SIZE))

    def _parameters(self):
        """Read and validate the values in the interface; raise ValueError if invalid."""
        try:
            sigmas = [float(s) for s in self.sigmas.get().replace(",", " ").split()]
            weights = [float(s) for s in self.weights.get().replace(",", " ").split()]
            lighting_sigma = (float(self.lighting_sigma.get())
                              if self.lighting_sigma.get().strip() else None)
            strength, ao_sigma = float(self.strength.get()), float(self.ao_sigma.get())
        except (ValueError, tk.TclError):
            raise ValueError(self.t("err_numeric")) from None
        if not sigmas or len(sigmas) != len(weights):
            raise ValueError(self.t("err_scale_count"))
        return dict(strength=strength, invert=self.invert.get(), tile=self.tile.get(),
                    flip_y=self.flip_y.get(), remove_lighting=self.remove_lighting.get(),
                    lighting_sigma=lighting_sigma, sigmas=sigmas, weights=weights,
                    ao_sigma=ao_sigma)

    def generate(self):
        if self.rgb is None:
            messagebox.showinfo(self.t("no_image_title"), self.t("no_image_msg"))
            return
        if "generate" in self.busy:
            return
        try:
            p = self._parameters()
        except ValueError as error:
            messagebox.showerror(self.t("param_error_title"), str(error))
            return
        rgb = self.rgb
        self.set_text("status", "status_computing")
        stages = progress_plan(p, rgb.shape[:2])
        total_cost = sum(cost for _, _, cost in stages)
        finished = {"count": 0, "cost": 0, "shown": -1}

        def report(fraction, index):
            """Send the progress to the main loop, but only when the shown whole
            percentage changes (a blur reports after every kernel cell)."""
            if round(100 * fraction) == finished["shown"]:
                return
            finished["shown"] = round(100 * fraction)
            key, values, _ = stages[min(index, len(stages) - 1)]
            self.queue.put((None, self._show_progress, (fraction, key, values)))

        def advance(_step=None, fraction=1.0):
            """Called by the worker thread: fraction < 1 while a stage is running,
            1.0 when it is finished."""
            index = finished["count"]
            if fraction < 1.0:
                report((finished["cost"] + fraction * stages[index][2]) / total_cost, index)
                return
            finished["cost"] += stages[index][2]
            finished["count"] += 1
            report(finished["cost"] / total_cost, finished["count"])

        def compute():
            t = time.perf_counter()
            steps = height_map_steps(rgb, p["remove_lighting"], p["lighting_sigma"],
                                     p["sigmas"], p["weights"], p["invert"], p["tile"],
                                     progress=advance)
            h = steps["height"]
            normal = normal_map(h, p["strength"], p["flip_y"], p["tile"])
            advance()
            ao = ambient_occlusion(h, p["ao_sigma"], p["tile"],
                                   progress=lambda f: advance(None, f) if f < 1.0 else None)
            advance()
            seconds = time.perf_counter() - t
            gx, gy = sobel(h, p["tile"])
            advance()
            # The preview always interprets the normal map in the OpenGL style.
            normal_gl = normal_map(h, p["strength"], False, p["tile"]) if p["flip_y"] else normal
            preview = build_preview_data(rgb, h, normal_gl)
            advance()
            return dict(p=p, steps=steps, normal=normal, ao=ao, gx=gx, gy=gy, seconds=seconds,
                        rgb=rgb, preview=preview)
        self._show_progress((0.0, stages[0][0], stages[0][1]))
        self.in_background("generate", compute, self._generation_done)

    # ------------------------------------------------------------ progress box

    def _build_progress_overlay(self):
        """A box in the middle of the window that stays while the maps are being
        generated, so the user cannot miss that work is in progress (the status
        bar at the bottom is easy to overlook)."""
        box = tk.Frame(self.root, background="#ffffff", highlightthickness=2,
                       highlightbackground="#3b6ea5", padx=28, pady=20)
        self.progress_title = ttk.Label(box, style="OverlayTitle.TLabel")
        self.progress_title.pack()
        ttk.Label(box, textvariable=self.texts["percent"],
                  style="OverlayPercent.TLabel").pack(pady=(8, 4))
        ttk.Progressbar(box, orient="horizontal", length=340, mode="determinate",
                        maximum=100.0, variable=self.progress_value).pack()
        ttk.Label(box, textvariable=self.texts["stage"], style="Overlay.TLabel",
                  foreground="#555").pack(pady=(8, 0))
        self.progress_overlay = box

    def _show_progress(self, state):
        fraction, key, values = state
        percent = round(100 * fraction)
        self.progress_value.set(percent)
        self.set_text("percent", "progress_percent", percent=percent)
        self.set_text("stage", key, **values)
        if not self.progress_overlay.winfo_ismapped():
            self.progress_overlay.place(relx=0.5, rely=0.5, anchor="center")
        self.progress_overlay.lift()

    def _hide_progress(self):
        self.progress_overlay.place_forget()

    def _generation_done(self, result):
        self._hide_progress()
        self.result = result
        self.preview = result["preview"]
        h, w = result["rgb"].shape[:2]
        self.set_text("time", "time_info", w=w, h=h, seconds=result["seconds"])
        self.set_text("status", "status_maps_ready")
        self._prepare_preview_images()
        self._show_result()

    def _show_result(self):
        """Show the last result in all tabs (after generating or a language change)."""
        result = self.result
        for name, array in (("height", result["steps"]["height"]),
                            ("normal", result["normal"]), ("ao", result["ao"])):
            show_on_label(self.map_labels[name], fit(pil_image(array), MAP_SIZE, MAP_SIZE))
        self._fill_steps()
        self.draw_preview()
        self.draw_tiling()

    def save(self):
        if self.result is None:
            messagebox.showinfo(self.t("no_maps_title"), self.t("no_maps_msg"))
            return
        folder = filedialog.askdirectory(title=self.t("dlg_output_folder"),
                                         initialdir=PROJECT_FOLDER)
        if not folder:
            return
        name = os.path.splitext(os.path.basename(self.input_path))[0]
        paths = save_maps(folder, name, self.result["steps"]["height"], self.result["normal"],
                          self.result["ao"] if self.save_ao.get() else None)
        self.set_text("status", "status_saved",
                      files=", ".join(os.path.basename(path) for path in paths.values()))
        messagebox.showinfo(self.t("saved_title"), "\n".join(paths.values()))

    # ========================================================== 2. Pipeline Steps

    def _steps_tab(self):
        tab = self._add_tab("tab_steps", padding=(MARGIN, MARGIN, 0, 0))
        ttk.Label(tab, wraplength=1200, text=self.t("steps_intro")).pack(anchor="w", pady=(0, 8))
        outer, self.steps_frame, self.steps_canvas = scrollable_frame(tab)
        outer.pack(fill="both", expand=True)

    def _card(self, index, title, description, image=None):
        """A step card: title, image and a one-sentence explanation."""
        card = ttk.Frame(self.steps_frame, padding=6, relief="groove")
        card.grid(row=index // 5, column=index % 5, padx=5, pady=5, sticky="n")
        ttk.Label(card, text=f"{index + 1}. {title}", style="Heading.TLabel",
                  wraplength=CARD_SIZE).pack(anchor="w")
        if image is not None:
            label = ttk.Label(card)
            label.pack(pady=3)
            show_on_label(label, fit(image, CARD_SIZE, CARD_SIZE))
        ttk.Label(card, text=description, wraplength=CARD_SIZE, foreground="#444").pack(anchor="w")
        return card

    def _histogram_card(self, index, title, description, gray):
        """Draw the histogram as bars on a canvas (256 bins)."""
        card = self._card(index, title, description)
        canvas = tk.Canvas(card, width=CARD_SIZE, height=120, bg="white", highlightthickness=0)
        canvas.pack(before=card.winfo_children()[1], pady=3)
        counts = histogram(gray).astype(np.float64)
        largest = max(counts.max(), 1)
        for i, count in enumerate(counts):
            x = i * CARD_SIZE / 256
            canvas.create_line(x, 120, x, 120 - 115 * count / largest, fill="#3b6ea5")

    def _fill_steps(self):
        for child in self.steps_frame.winfo_children():
            child.destroy()
        r = self.result
        steps, p = r["steps"], r["p"]
        index = 0

        def add(name, array, suffix="", **values):
            nonlocal index
            self._card(index, self.t(f"step_{name}_title", **values),
                       self.t(f"step_{name}_desc", **values) + suffix, pil_image(array))
            index += 1

        def add_histogram(name, gray):
            nonlocal index
            self._histogram_card(index, self.t(f"step_{name}_title"),
                                 self.t(f"step_{name}_desc"), gray)
            index += 1

        add("original", r["rgb"])
        add("gray", steps["gray"] / 255)
        if steps["lighting_removed"] is not None:
            sigma = p["lighting_sigma"] or default_lighting_sigma(steps["gray"].shape)
            add("lighting", steps["lighting_removed"] / 255, sigma=f"{sigma:g}")
            before = steps["lighting_removed"]
        else:
            before = steps["gray"]
        add_histogram("hist_before", before)
        add("equalized", steps["equalized"])
        add_histogram("hist_after", steps["equalized"] * 255)
        for sigma, weight, blurred in steps["scales"]:
            add("scale", blurred, sigma=f"{sigma:g}", weight=f"{weight:g}")
        self._card(index, self.t("step_height_title"),
                   self.t("step_height_desc_inverted" if p["invert"] else "step_height_desc"),
                   pil_image(steps["height"]))
        index += 1
        add("gx", gradient_image(r["gx"]))
        add("gy", gradient_image(r["gy"]))
        add("normal", r["normal"], strength=f"{p['strength']:g}",
            suffix=self.t("step_normal_flipped") if p["flip_y"] else "")
        add("ao", r["ao"], sigma=f"{p['ao_sigma']:g}")
        self.steps_canvas.yview_moveto(0)

    # ============================================================ 3. Light Preview

    def _preview_tab(self):
        tab = self._add_tab("tab_preview")
        top = ttk.Frame(tab)
        top.pack(fill="x")
        for value in (1, 2, 3, 4):
            ttk.Radiobutton(top, text=self.t(f"mode_{value}"), value=value, variable=self.mode,
                            command=self.draw_preview).pack(side="left", padx=(0, 14))
        ttk.Label(top, textvariable=self.light_text, font=("Consolas", 10)).pack(side="right")
        ttk.Label(tab, foreground="#444", wraplength=1250,
                  text=self.t("preview_help")).pack(anchor="w", pady=6)
        self.preview_canvas = tk.Canvas(tab, bg="#1e1e22", highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True)
        self.preview_canvas.bind("<Motion>", self._on_mouse_move)

    def _prepare_preview_images(self):
        dw, dh = self.preview["size"]
        self.preview_normal = ImageTk.PhotoImage(
            Image.fromarray(self.preview["normal_rgb"]).resize((dw, dh), Image.LANCZOS))
        self.preview_height = ImageTk.PhotoImage(
            Image.fromarray(self.preview["height_rgb"]).resize((dw, dh), Image.LANCZOS))
        self.mouse = (dw // 4, dh // 4)              # at the start the light comes from the top left

    def _on_mouse_move(self, event):
        """Instead of drawing on every mouse event we draw at most ~60 frames/s."""
        self.mouse = (event.x, event.y)
        if not self.draw_pending:
            self.draw_pending = True
            self.root.after(16, self.draw_preview)

    def draw_preview(self):
        self.draw_pending = False
        c = self.preview_canvas
        c.delete("all")
        if self.preview is None:
            c.create_text(20, 20, anchor="nw", fill="white", text=self.t("preview_no_maps"))
            return
        dw, dh = self.preview["size"]
        mode = self.mode.get()
        width = 2 * dw + MARGIN if mode == 4 else dw
        light = light_direction(self.mouse[0], self.mouse[1], width / 2, dh / 2, max(dw, dh) / 2)
        self.light_text.set(self.t("light_info", x=light[0], y=light[1], z=light[2]))

        def draw(array_01, x):
            photo = ImageTk.PhotoImage(pil_image(array_01))
            c.create_image(x, 0, image=photo, anchor="nw")
            return photo

        if mode == 1:
            self._photos = [draw(shade(self.preview["color"], self.preview["normals"], light), 0)]
        elif mode == 2:
            c.create_image(0, 0, image=self.preview_normal, anchor="nw")
        elif mode == 3:
            c.create_image(0, 0, image=self.preview_height, anchor="nw")
        else:
            plain, mapped = compare(self.preview, light)
            self._photos = [draw(plain, 0), draw(mapped, dw + MARGIN)]
            for x, key in ((0, "preview_plain"), (dw + MARGIN, "preview_mapped")):
                text = c.create_text(x + 10, 10, anchor="nw", fill="white", text=self.t(key),
                                     font=("Segoe UI", 10, "bold"))
                x0, y0, x1, y1 = c.bbox(text)
                c.tag_lower(c.create_rectangle(x0 - 5, y0 - 3, x1 + 5, y1 + 3, fill="#000000",
                                               outline=""), text)
        if mode in (1, 4):                            # position of the light source
            mx, my = self.mouse
            c.create_oval(mx - 6, my - 6, mx + 6, my + 6, outline="#ffe066", width=2)

    # ============================================================= 4. Tiling Check

    def _tiling_tab(self):
        tab = self._add_tab("tab_tiling")
        top = ttk.Frame(tab)
        top.pack(fill="x")
        for value in ("original", "height", "normal", "ao"):
            ttk.Radiobutton(top, text=self.t("tile_" + value), value=value,
                            variable=self.tiling_map,
                            command=self.draw_tiling).pack(side="left", padx=(0, 12))
        ttk.Label(top, text=self.t("repeat")).pack(side="left")
        ttk.Spinbox(top, from_=2, to=4, width=4, textvariable=self.tiling_repeat,
                    command=self.draw_tiling).pack(side="left", padx=4)
        ttk.Label(tab, foreground="#444", wraplength=1250,
                  text=self.t("tiling_help")).pack(anchor="w", pady=6)
        ttk.Label(tab, textvariable=self.texts["tiling"], style="Heading.TLabel").pack(anchor="w")
        self.tiling_label = ttk.Label(tab)
        self.tiling_label.pack(pady=6)

    def draw_tiling(self):
        if self.result is None:
            return
        r = self.result
        array = {"original": r["rgb"], "height": r["steps"]["height"],
                 "normal": r["normal"], "ao": r["ao"]}[self.tiling_map.get()]
        try:
            n = int(self.tiling_repeat.get())
        except (ValueError, tk.TclError):
            n = 3
        image = pil_image(array)
        tiled = Image.new(image.mode, (image.width * n, image.height * n))
        for i in range(n):
            for j in range(n):
                tiled.paste(image, (j * image.width, i * image.height))
        show_on_label(self.tiling_label, fit(tiled, 620, 620))
        mode_key = "tile_on" if r["p"]["tile"] else "tile_off"
        self.set_text("tiling", "tiling_info", n=n, mode=lambda: self.t(mode_key))

    # =================================================================== 5. Tests

    def _tests_tab(self):
        tab = self._add_tab("tab_tests")
        top = ttk.Frame(tab)
        top.pack(fill="x")
        self.test_button = ttk.Button(top, text=self.t("run_tests"), style="Big.TButton",
                                      command=self.run_tests)
        self.test_button.pack(side="left")
        ttk.Label(top, textvariable=self.texts["tests"], wraplength=1000).pack(side="left", padx=12)
        frame = ttk.Frame(tab)
        frame.pack(fill="both", expand=True, pady=8)
        self.test_output = tk.Text(frame, font=("Consolas", 10), wrap="none")
        bar = ttk.Scrollbar(frame, command=self.test_output.yview)
        self.test_output.configure(yscrollcommand=bar.set)
        self.test_output.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.test_output.tag_configure("pass", foreground="#1a7f37")
        self.test_output.tag_configure("fail", foreground="#c0392b", font=("Consolas", 10, "bold"))
        self.test_output.tag_configure("summary", font=("Consolas", 11, "bold"))

    def run_tests(self):
        """Run test_operations.py in a separate Python process (exactly the same
        as running it on the command line) and copy its output to the window
        line by line."""
        self.test_lines = []
        self.test_output.delete("1.0", "end")
        self.set_text("tests", "tests_running")
        environment = dict(os.environ, PYTHONIOENCODING="utf-8")

        def run():
            process = subprocess.Popen(
                [sys.executable, "-u", os.path.join(PROJECT_FOLDER, "test_operations.py")],
                cwd=PROJECT_FOLDER, env=environment, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for line in process.stdout:
                self.queue.put((None, self._test_line, line))
            return process.wait()
        self.in_background("tests", run, self._tests_done)

    def _test_line(self, line):
        self.test_lines.append(line)
        self._insert_test_line(line)

    def _insert_test_line(self, line):
        tag = ("pass" if line.startswith("PASS") else "fail" if line.startswith("FAIL")
               else "summary" if TEST_SUMMARY.search(line) else None)
        self.test_output.insert("end", line, tag)
        self.test_output.see("end")

    def _tests_done(self, exit_code):
        summary = TEST_SUMMARY.search("".join(self.test_lines[-3:]))
        if summary is None:
            self.set_text("tests", "tests_no_summary", code=exit_code)
            return
        passed, total = summary.groups()
        self.set_text("tests", "tests_all_passed" if exit_code == 0 else "tests_some_failed",
                      passed=passed, total=total)

    # ====================================================== 6. OpenCV Verification

    def _verify_tab(self):
        tab = self._add_tab("tab_verify")
        top = ttk.Frame(tab)
        top.pack(fill="x")
        self.verify_button = ttk.Button(top, text=self.t("run_verify"), style="Big.TButton",
                                        command=self.run_verification)
        self.verify_button.pack(side="left")
        ttk.Label(top, textvariable=self.texts["verify"], wraplength=1000).pack(side="left", padx=12)

        ttk.Label(tab, text=self.t("accuracy_title"), style="Heading.TLabel").pack(
            anchor="w", pady=(12, 2))
        self.accuracy_table = self._table(tab, [("col_operation", 190), ("col_largest_diff", 130),
                                                ("col_tolerance", 90), ("col_result", 80),
                                                ("col_note", 420)], 7)
        ttk.Label(tab, text=self.t("speed_title"), style="Heading.TLabel").pack(
            anchor="w", pady=(12, 2))
        self.speed_table = self._table(tab, [("col_size", 100), ("col_operation", 200),
                                             ("col_our_code", 120), ("col_opencv", 120),
                                             ("col_ratio", 90)], 9)
        ttk.Label(tab, foreground="#444", wraplength=1250,
                  text=self.t("verify_note")).pack(anchor="w", pady=8)

    def _table(self, parent, columns, row_count):
        table = ttk.Treeview(parent, columns=[key for key, _ in columns], show="headings",
                             height=row_count)
        for key, width in columns:
            table.heading(key, text=self.t(key))
            table.column(key, width=width, anchor="w")
        table.tag_configure("fail", foreground="#c0392b")
        table.pack(anchor="w")
        return table

    def run_verification(self):
        if PROJECT_FOLDER not in sys.path:
            sys.path.insert(0, PROJECT_FOLDER)
        import verify_opencv as verification
        if verification.cv2 is None:
            self.set_text("verify", "verify_no_cv2")
            return
        self.accuracy_rows, self.speed_rows = [], []
        self._fill_accuracy_table()
        self._fill_speed_table()
        self.set_text("verify", "verify_accuracy_running", version=verification.cv2.__version__)

        def run():
            rows = [comparison() for comparison in verification.COMPARISONS]
            self.queue.put((None, self._accuracy_ready, rows))
            return verification.speed_table()
        self.in_background("verify", run, self._speed_ready)

    def _accuracy_ready(self, rows):
        self.accuracy_rows = rows
        self._fill_accuracy_table()
        self.set_text("verify", "verify_speed_running")

    def _speed_ready(self, rows):
        self.speed_rows = rows
        self._fill_speed_table()
        self.set_text("verify", "verify_done")

    def _fill_accuracy_table(self):
        table = self.accuracy_table
        table.delete(*table.get_children())
        for name, difference, tolerance, note in self.accuracy_rows:
            ok = difference <= tolerance
            table.insert("", "end", tags=() if ok else ("fail",), values=(
                translate_data(self.language, name), f"{difference:.2e}", f"{tolerance:.0e}",
                self.t("result_pass" if ok else "result_fail"),
                translate_data(self.language, note)))

    def _fill_speed_table(self):
        table = self.speed_table
        table.delete(*table.get_children())
        for size, name, t_ours, t_ocv, ratio in self.speed_rows:
            table.insert("", "end", values=(size, translate_data(self.language, name),
                                            f"{t_ours:.1f} ms", f"{t_ocv:.1f} ms", f"{ratio:.0f}x"))

    # ========================================================== 7. Using in Unity

    def _unity_tab(self):
        tab = self._add_tab("tab_unity")
        text = tk.Text(tab, wrap="word", font=("Segoe UI", 11), relief="flat",
                       background=self.root.cget("background"))
        text.pack(fill="both", expand=True)
        text.tag_configure("heading", font=("Segoe UI", 13, "bold"), spacing1=10, spacing3=4)
        for heading, lines in self.t("unity_sections"):
            text.insert("end", heading + "\n", "heading")
            for line in lines:
                text.insert("end", line + "\n")
        text.configure(state="disabled")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m texture_tool.gui",
                                     description="Tabbed interface of the game texture tool.")
    parser.add_argument("--lang", choices=sorted(LANGUAGES), default=None,
                        help="interface language (default: the system language; it can also "
                             "be changed in the window)")
    args = parser.parse_args(argv)

    if sys.platform == "win32":
        # With Windows scaling (125%, 150%) we make the application DPI aware so
        # that the text is not blurry and the window fits on the screen.
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    App(root, args.lang)
    root.mainloop()


if __name__ == "__main__":
    main()
