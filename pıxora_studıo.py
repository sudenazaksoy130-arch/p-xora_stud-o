from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageEnhance
from PIL import ImageFilter, ImageFont, ImageOps, ImageTk
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox
import customtkinter as ctk
import io
import json
import os
import random
import tkinter as tk
import zipfile
import tempfile

"""PIXORA STUDIO - Premium Photo Collage Editor"""

BG, PANEL, PANEL2 = "#11131A", "#191C25", "#242936"
ACCENT, WHITE, MUTED = "#9B8AFB", "#F2F3F8", "#9298A9"

SIZES = {
    "Klasik 4:3": (1200, 900),
    "Kare 1:1": (1200, 1200),
    "Dikey 4:5": (1080, 1350),
    "Hikaye 9:16": (1080, 1920),
    "Geniş 16:9": (1920, 1080)
}

TEMPLATES = {
    "2 Dikey": 2, "2 Yatay": 2, "3 Klasik": 3,
    "3 Yatay": 3, "4 Izgara": 4, "4 Şerit": 4,
    "Büyük Üst": 4, "Mozaik 5": 5, "6 Izgara": 6,
    "9 Izgara": 9, "12 Izgara": 12, "Tek": 1
}

FILTERS = [
    "Orijinal", "Siyah Beyaz", "Sepya", "Canlı",
    "Sıcak", "Soğuk", "Negatif"
]

DEFAULTS = {
    "zoom": 1.0, "rotation": 0, "flip": False,
    "filter": "Orijinal", "brightness": 1.0,
    "contrast": 1.0, "color": 1.0,
    "sharpness": 1.0, "blur": 0.0,
    "px": 0.5, "py": 0.5
}

DESIGN = {
    "frame": 0, "frame_color": "#FFFFFF",
    "shadow": False, "gradient": False,
    "color2": "#9B8AFB", "direction": "Dikey"
}

EDIT_KEYS = (
    "rotation", "flip", "filter", "brightness",
    "contrast", "color", "sharpness", "blur"
)

EXPORT_SCALES = {
    "1x Standart": 1,
    "2x Yüksek": 2,
    "3x Baskı Kalitesi": 3
}

NEW_TEXT = {
    "text": "Yeni metin", "size": 70,
    "color": "#FFFFFF", "bg": "#000000",
    "opacity": 0.4, "font": "Segoe UI",
    "bold": True, "italic": False,
    "x": 0.5, "y": 0.5
}

FONTS = {
    "Segoe UI": ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"),
    "Arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
    "Times New Roman": ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
    "Georgia": ("georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"),
    "Verdana": ("verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"),
    "Comic Sans": ("comic.ttf", "comicbd.ttf", "comici.ttf", "comicz.ttf"),
    "Impact": ("impact.ttf",)
}

OLD = {
    "2 Vertical": "2 Dikey", "2 Horizontal": "2 Yatay",
    "3 Classic": "3 Klasik", "3 Horizontal": "3 Yatay",
    "4 Grid": "4 Izgara", "6 Grid": "6 Izgara",
    "9 Grid": "9 Izgara", "Original": "Orijinal",
    "Black & White": "Siyah Beyaz", "Sepia": "Sepya",
    "Vivid": "Canlı", "Top": "Üst",
    "Center": "Orta", "Bottom": "Alt"
}


class Gorsel:

    def get_cells(self, width, height):
        g, name = self.margin, self.template

        if name == "3 Klasik":
            left = (width - 3 * g) * .62
            x = 2 * g + left
            h = (height - 3 * g) / 2
            return [
                (g, g, g + left, height - g),
                (x, g, width - g, g + h),
                (x, 2 * g + h, width - g, height - g)
            ]

        if name == "Büyük Üst":
            top = (height - 3 * g) * .65
            w = (width - 4 * g) / 3
            return [(g, g, width - g, g + top)] + [
                (
                    g + c * (w + g),
                    2 * g + top,
                    g + c * (w + g) + w,
                    height - g
                )
                for c in range(3)
            ]

        if name == "Mozaik 5":
            half = (width - 3 * g) / 2
            w, h = (half - g) / 2, (height - 3 * g) / 2
            x = 2 * g + half
            return [(g, g, g + half, height - g)] + [
                (
                    x + c * (w + g),
                    g + r * (h + g),
                    x + c * (w + g) + w,
                    g + r * (h + g) + h
                )
                for r in range(2)
                for c in range(2)
            ]

        cols, rows = {
            "2 Dikey": (2, 1),
            "2 Yatay": (1, 2),
            "3 Yatay": (1, 3),
            "4 Izgara": (2, 2),
            "6 Izgara": (3, 2),
            "9 Izgara": (3, 3),
            "Tek": (1, 1),
            "4 Şerit": (4, 1),
            "12 Izgara": (4, 3)
        }[name]

        w = (width - (cols + 1) * g) / cols
        h = (height - (rows + 1) * g) / rows

        return [
            (
                g + c * (w + g),
                g + r * (h + g),
                g + c * (w + g) + w,
                g + r * (h + g) + h
            )
            for r in range(rows)
            for c in range(cols)
        ]

    def edited_image(self, item, max_side=None):
        image = item["image"].copy()

        if max_side:
            image.thumbnail(
                (max_side, max_side),
                Image.Resampling.LANCZOS
            )

        if item.get("rotation", 0) % 360:
            image = image.rotate(
                item["rotation"],
                expand=True,
                resample=Image.Resampling.BICUBIC
            )

        if item.get("flip", False):
            image = ImageOps.mirror(image)

        alpha = image.getchannel("A") if image.mode == "RGBA" else None
        rgb = image.convert("RGB")
        name = item.get("filter", "Orijinal")

        if name == "Siyah Beyaz":
            rgb = ImageOps.grayscale(rgb).convert("RGB")
        elif name == "Sepya":
            rgb = ImageOps.colorize(
                ImageOps.grayscale(rgb),
                "#2B1B0E", "#FFF0D0"
            )
        elif name == "Canlı":
            rgb = ImageEnhance.Color(rgb).enhance(1.45)
        elif name in ("Sıcak", "Soğuk"):
            tint = "#FF9A3C" if name == "Sıcak" else "#3C8CFF"
            rgb = Image.blend(
                rgb, Image.new("RGB", rgb.size, tint), .12
            )
        elif name == "Negatif":
            rgb = ImageOps.invert(rgb)

        for key, tool in (
            ("brightness", ImageEnhance.Brightness),
            ("contrast", ImageEnhance.Contrast),
            ("color", ImageEnhance.Color),
            ("sharpness", ImageEnhance.Sharpness)
        ):
            value = float(item.get(key, 1.0))
            if value != 1.0:
                rgb = tool(rgb).enhance(value)

        blur = float(item.get("blur", 0.0))
        if blur:
            rgb = rgb.filter(
                ImageFilter.GaussianBlur(
                    blur * max(rgb.size) / 1000
                )
            )

        if alpha is not None:
            rgb.putalpha(alpha)

        return rgb

    def compose(self, s, preview, transparent=False):
        size = (
            max(1, int(self.canvas_w * s)),
            max(1, int(self.canvas_h * s))
        )

        output = (
            Image.new("RGBA", size)
            if transparent
            else self.background(size).convert("RGBA")
        )

        cells = [
            tuple(int(v * s) for v in c)
            for c in self.get_cells(self.canvas_w, self.canvas_h)
        ]

        if self.design["shadow"]:
            shade = Image.new("L", size, 0)
            off = int(10 * s)

            for x1, y1, x2, y2 in cells:
                ImageDraw.Draw(shade).rounded_rectangle(
                    (x1 + off, y1 + off, x2 + off, y2 + off),
                    radius=int(self.radius * s),
                    fill=130
                )

            layer = Image.new("RGBA", size, "black")
            layer.putalpha(
                shade.filter(ImageFilter.GaussianBlur(12 * s))
            )
            output.alpha_composite(layer)

        draw = ImageDraw.Draw(output)

        if preview:
            self.overflow = {}

        for i, (x1, y1, x2, y2) in enumerate(cells):
            w, h = max(1, x2 - x1), max(1, y2 - y1)
            radius = min(int(self.radius * s), w // 2, h // 2)
            box = (x1, y1, x1 + w - 1, y1 + h - 1)

            if self.slots[i] is not None:
                tile, over = self.cell_tile(
                    self.photos[self.slots[i]], w, h, preview
                )

                mask = Image.new("L", (w, h), 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (0, 0, w - 1, h - 1),
                    radius=radius,
                    fill=255
                )

                output.paste(tile, (x1, y1), mask)

                if preview:
                    self.overflow[i] = over

                if self.design["frame"]:
                    draw.rounded_rectangle(
                        box,
                        radius=radius,
                        outline=self.design["frame_color"],
                        width=max(1, int(self.design["frame"] * s))
                    )

            elif preview:
                draw.rounded_rectangle(
                    box, radius=radius, fill="#D9DCE5"
                )
                draw.text(
                    (x1 + w // 2, y1 + h // 2),
                    "+ Fotoğraf",
                    fill="#555A68",
                    anchor="mm",
                    font=ImageFont.load_default(size=14)
                )

            if preview and i == self.selected_index:
                draw.rounded_rectangle(
                    box, radius=radius,
                    outline=ACCENT, width=3
                )

        output = self.draw_texts(output, s, preview)
        return output if transparent else output.convert("RGB")

    def render_collage(self):
        self.render_job = None

        if not hasattr(self, "canvas") or not self.winfo_exists():
            return

        cw = max(self.canvas.winfo_width(), 400)
        ch = max(self.canvas.winfo_height(), 300)

        scale = max(
            .01,
            min(
                (cw - 70) / self.canvas_w,
                (ch - 70) / self.canvas_h
            ) * self.zoom
        )

        image = self.compose(scale, preview=True)
        dw, dh = image.size
        x0, y0 = (cw - dw) // 2, (ch - dh) // 2

        self.preview_tk = ImageTk.PhotoImage(image)
        self.canvas.delete("all")
        self.canvas.create_image(
            x0, y0, anchor="nw", image=self.preview_tk
        )
        self.canvas_box = (x0, y0, dw, dh)

        if self.photos or self.texts:
            self.hint.place_forget()
        else:
            self.hint.place(relx=.5, rely=.5, anchor="center")

    def on_canvas_resize(self, event):
        if self.resize_job:
            self.after_cancel(self.resize_job)
        self.resize_job = self.after(60, self.render_collage)

    def request_render(self):
        if self.render_job is None:
            self.render_job = self.after(40, self.render_collage)

    def cell_tile(self, item, w, h, preview):
        source = item["image"]
        key = (
            id(source), preview, w, h
        ) + tuple(item[k] for k in DEFAULTS)

        if preview and key in self.tiles:
            return self.tiles[key][1:]

        base_key = (
            id(source),
        ) + tuple(item[k] for k in EDIT_KEYS)

        if preview and base_key in self.bases:
            base = self.bases[base_key][1]
        else:
            base = self.edited_image(
                item, 1000 if preview else None
            )
            if preview:
                if len(self.bases) > 40:
                    self.bases.clear()
                self.bases[base_key] = (source, base)

        image = ImageOps.fit(
            base,
            (
                max(1, int(w * item["zoom"])),
                max(1, int(h * item["zoom"]))
            ),
            Image.Resampling.BILINEAR
            if preview else Image.Resampling.LANCZOS
        )

        over = (image.width - w, image.height - h)
        left = int(over[0] * item["px"])
        top = int(over[1] * item["py"])
        tile = image.crop((left, top, left + w, top + h))

        if preview:
            if len(self.tiles) > 80:
                self.tiles.clear()
            self.tiles[key] = (source, tile, over)

        return tile, over

    def background(self, size):
        first = Image.new("RGB", size, self.bg_color)

        if not self.design["gradient"]:
            return first

        down = Image.linear_gradient("L").resize(size)
        across = Image.linear_gradient("L").transpose(
            Image.Transpose.ROTATE_90
        ).resize(size)

        mask = {
            "Dikey": down,
            "Yatay": across,
            "Çapraz": ImageChops.add(down, across, scale=2)
        }[self.design["direction"]]

        return Image.composite(
            Image.new("RGB", size, self.design["color2"]),
            first,
            mask
        )

    def load_font(self, t, size):
        font_name = t.get("font", "Segoe UI")
        files = FONTS.get(font_name, FONTS["Segoe UI"])
        style_index = (
            int(bool(t.get("bold"))) +
            2 * int(bool(t.get("italic")))
        )
        name = files[min(style_index, len(files) - 1)]
        candidates = [name]

        windir = os.environ.get("WINDIR")
        if windir:
            candidates.append(
                str(Path(windir) / "Fonts" / name)
            )

        candidates.extend([
            str(Path.home() / ".fonts" / name),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
            "DejaVuSans.ttf"
        ])

        for candidate in candidates:
            try:
                return ImageFont.truetype(
                    candidate, max(8, int(size))
                )
            except (OSError, ValueError):
                continue

        try:
            return ImageFont.load_default(size=max(8, int(size)))
        except TypeError:
            return ImageFont.load_default()

    def draw_texts(self, output, s, preview):
        boxes = []

        for i, t in enumerate(self.texts):
            layer = Image.new("RGBA", output.size)
            draw = ImageDraw.Draw(layer)
            font = self.load_font(
                t, max(8, int(t["size"] * s))
            )

            xy = (
                t["x"] * output.width,
                t["y"] * output.height
            )

            text = t["text"] or " "
            x1, y1, x2, y2 = draw.textbbox(
                xy, text, font=font, anchor="mm"
            )

            pad = max(4, int(t["size"] * s * .2))
            box = (
                x1 - pad, y1 - pad,
                x2 + pad, y2 + pad
            )

            if t["opacity"]:
                fill = ImageColor.getrgb(t["bg"]) + (
                    int(t["opacity"] * 255),
                )
                draw.rounded_rectangle(
                    box, radius=pad, fill=fill
                )

            draw.text(
                xy, text, font=font,
                anchor="mm", fill=t["color"]
            )

            output = Image.alpha_composite(output, layer)
            boxes.append(tuple(v / s for v in box))

            if preview and i == self.text_index:
                ImageDraw.Draw(output).rectangle(
                    box, outline=ACCENT, width=2
                )

        if preview:
            self.text_boxes = boxes

        return output


class Arayuz:

    def build_interface(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.create_topbar()
        self.create_sidebar()
        self.create_workspace()
        self.create_inspector()
        self.create_statusbar()

    def create_topbar(self):
        top = ctk.CTkFrame(
            self, height=68, fg_color=PANEL,
            corner_radius=0
        )
        top.grid(
            row=0, column=0, columnspan=3, sticky="ew"
        )
        top.pack_propagate(False)

        ctk.CTkLabel(
            top, text="PIXORA",
            font=("Segoe UI", 26, "bold"),
            text_color=ACCENT
        ).pack(side="left", padx=(22, 3))

        ctk.CTkLabel(
            top, text="STUDIO",
            font=("Segoe UI", 17, "bold"),
            text_color=WHITE
        ).pack(side="left", pady=(5, 0))

        ctk.CTkLabel(
            top, text="CREATIVE COLLAGE WORKSPACE",
            font=("Segoe UI", 9, "bold"),
            text_color=MUTED
        ).pack(side="left", padx=(18, 0), pady=(9, 0))

        for text, command, color, width in (
            ("Dışa Aktar ↗", self.export_image, ACCENT, 112),
            ("Projeyi Kaydet", self.save_project, PANEL2, 112),
            ("＋ Metin", self.add_text, PANEL2, 82),
            ("↷ Yinele", self.redo, PANEL2, 82),
            ("↶ Geri Al", self.undo, PANEL2, 82)
        ):
            ctk.CTkButton(
                top, text=text, width=width,
                fg_color=color, command=command
            ).pack(side="right", padx=4)

    def create_sidebar(self):
        side = ctk.CTkFrame(
            self, width=260, fg_color=PANEL,
            corner_radius=0
        )
        side.grid(row=1, column=0, sticky="nsew")
        side.pack_propagate(False)

        def heading(text):
            ctk.CTkLabel(
                side, text=text, text_color=MUTED,
                font=("Segoe UI", 11, "bold")
            ).pack(anchor="w", padx=18, pady=(12, 4))

        ctk.CTkButton(
            side, text="＋  Fotoğraf Ekle", height=42,
            corner_radius=12, fg_color=ACCENT,
            command=self.add_photos
        ).pack(fill="x", padx=14, pady=(16, 0))

        heading("ŞABLONLAR")
        grid = ctk.CTkFrame(
            side, fg_color="transparent"
        )
        grid.pack(padx=10)

        self.template_buttons = {}

        for n, name in enumerate(TEMPLATES):
            icon = self.template_icon(name)
            button = ctk.CTkButton(
                grid, text="", width=68, height=52,
                fg_color=PANEL2, border_color=ACCENT,
                image=ctk.CTkImage(icon, size=(52, 39)),
                command=lambda x=name: self.change_template(x)
            )
            button.grid(
                row=n // 3, column=n % 3,
                padx=3, pady=3
            )
            self.template_buttons[name] = button

        heading("FOTOĞRAFLARIM")

        self.photo_count = ctk.CTkLabel(
            side, text="0 fotoğraf", text_color=MUTED
        )
        self.photo_count.pack(anchor="w", padx=18)

        self.photo_list = ctk.CTkScrollableFrame(
            side, fg_color="transparent"
        )
        self.photo_list.pack(
            fill="both", expand=True, padx=8, pady=5
        )

    def template_icon(self, name):
        old = self.template, self.margin
        self.template, self.margin = name, 6

        icon = Image.new("RGB", (104, 78), PANEL2)
        draw = ImageDraw.Draw(icon)

        for cell in self.get_cells(104, 78):
            draw.rounded_rectangle(
                cell, radius=4, fill=MUTED
            )

        self.template, self.margin = old
        return icon

    def update_template_buttons(self):
        for name, button in self.template_buttons.items():
            button.configure(
                border_width=2 if name == self.template else 0
            )

    def create_workspace(self):
        work = ctk.CTkFrame(
            self, fg_color=BG, corner_radius=0
        )
        work.grid(row=1, column=1, sticky="nsew")
        work.grid_rowconfigure(1, weight=1)
        work.grid_columnconfigure(0, weight=1)

        toolbar = ctk.CTkFrame(
            work, fg_color=BG
        )
        toolbar.grid(
            row=0, column=0, sticky="ew",
            padx=15, pady=7
        )

        self.add_tools(toolbar)

        self.zoom_label = ctk.CTkLabel(
            toolbar, text="100%",
            text_color=MUTED, width=50
        )
        self.zoom_label.pack(side="right")

        for text, step in (("+", .1), ("−", -.1)):
            ctk.CTkButton(
                toolbar, text=text, width=32,
                fg_color=PANEL2,
                command=lambda s=step: self.change_zoom(s)
            ).pack(side="right", padx=3)

        frame = ctk.CTkFrame(
            work, fg_color="#252936",
            corner_radius=12
        )
        frame.grid(
            row=1, column=0, sticky="nsew",
            padx=18, pady=(3, 18)
        )
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            frame, bg="#252936",
            highlightthickness=0
        )
        self.canvas.grid(
            row=0, column=0, sticky="nsew",
            padx=10, pady=10
        )

        for event, handler in (
            ("<Configure>", self.on_canvas_resize),
            ("<ButtonPress-1>", self.canvas_press),
            ("<B1-Motion>", self.canvas_motion),
            ("<ButtonRelease-1>", self.canvas_release),
            ("<ButtonPress-3>", self.pan_press),
            ("<B3-Motion>", self.pan_motion),
            ("<ButtonRelease-3>", self.pan_release),
            ("<Double-Button-1>", self.reset_position),
            ("<MouseWheel>", self.wheel_zoom)
        ):
            self.canvas.bind(event, handler)

        self.hint = ctk.CTkLabel(
            frame,
            text="PIXORA STUDIO\n\nBaşlamak için fotoğraf ekle",
            text_color="#7D8293",
            font=("Segoe UI", 19, "bold")
        )
        self.hint.place(
            relx=.5, rely=.5, anchor="center"
        )

    def add_tools(self, bar):
        self.pending = None
        self.resize_job = None
        self.drag_cell = None
        self.pan_start = None

        self.size_menu = ctk.CTkOptionMenu(
            bar, values=list(SIZES), width=140,
            fg_color=PANEL2, command=self.change_size
        )
        self.size_menu.pack(side="left", padx=4)

        for text, command in (
            ("Aç (Ctrl+L)", self.open_project),
            ("Doldur", self.auto_fill),
            ("Karıştır", self.shuffle_cells),
            ("Görünümü Sıfırla", self.reset_view)
        ):
            ctk.CTkButton(
                bar, text=text, width=80,
                fg_color=PANEL2, command=command
            ).pack(side="left", padx=3)

        self.bind_all(
            "<Control-l>", lambda e: self.open_project()
        )

        self.bind_all(
            "<Delete>",
            lambda e: None
            if isinstance(e.widget, tk.Entry)
            else self.delete_text()
            if self.current_text()
            else self.remove_from_cell()
        )

    def create_inspector(self):
        tabs = ctk.CTkTabview(
            self, width=290, fg_color=PANEL,
            segmented_button_selected_color=ACCENT
        )
        tabs.grid(
            row=1, column=2, sticky="nsew",
            padx=6, pady=(0, 6)
        )

        pages = {}
        for name in ("Tasarım", "Fotoğraf", "Metin", "Katman"):
            pages[name] = ctk.CTkScrollableFrame(
                tabs.add(name), fg_color="transparent"
            )
            pages[name].pack(fill="both", expand=True)

        def button(parent, text, command):
            ctk.CTkButton(
                parent, text=text, fg_color=PANEL2,
                command=command
            ).pack(fill="x", padx=6, pady=3)

        def label(parent, text):
            w = ctk.CTkLabel(
                parent, text=text,
                text_color=MUTED, height=20
            )
            w.pack(anchor="w", padx=6, pady=(6, 0))
            return w

        def slider(
            parent, title, start, end,
            value, command, fmt=".0f"
        ):
            w = label(parent, title)

            def moved(v):
                self.set_slider(s, v)
                command(v)

            s = ctk.CTkSlider(
                parent, from_=start, to=end,
                command=moved, button_color=ACCENT
            )
            s.caption_label = w
            s.title = title
            s.fmt = fmt

            self.set_slider(s, value)
            s.pack(fill="x", padx=6, pady=4)

            s.bind(
                "<ButtonPress-1>",
                lambda e: self.save_history(),
                add="+"
            )
            s.bind(
                "<ButtonRelease-1>",
                lambda e: self.save_history(),
                add="+"
            )
            return s

        def menu(parent, values, command):
            m = ctk.CTkOptionMenu(
                parent, values=list(values),
                fg_color=PANEL2, command=command
            )
            m.pack(fill="x", padx=6, pady=4)
            return m

        def switch(parent, text, command):
            w = ctk.CTkSwitch(
                parent, text=text,
                progress_color=ACCENT
            )
            w.configure(
                command=lambda: command(bool(w.get()))
            )
            w.pack(anchor="w", padx=6, pady=4)
            return w

        page = pages["Tasarım"]

        self.margin_slider = slider(
            page, "Boşluk", 0, 60,
            self.margin, self.change_margin
        )
        self.radius_slider = slider(
            page, "Köşe", 0, 80,
            self.radius, self.change_radius
        )
        self.frame_slider = slider(
            page, "Çerçeve kalınlığı", 0, 30, 0,
            lambda v: self.set_design("frame", int(v))
        )

        button(
            page, "Çerçeve Rengi",
            lambda: self.pick_design_color("frame_color")
        )

        self.switches = {
            key: switch(
                page, text,
                lambda v, k=key: self.set_design(k, v, save=True)
            )
            for key, text in (
                ("shadow", "Gölge"),
                ("gradient", "Renk geçişi")
            )
        }

        self.direction_menu = menu(
            page, ("Dikey", "Yatay", "Çapraz"),
            lambda v: self.set_design("direction", v, save=True)
        )

        self.bg_label = ctk.CTkLabel(
            page, text=self.bg_color,
            fg_color=self.bg_color,
            text_color="#777777",
            corner_radius=6
        )
        self.bg_label.pack(fill="x", padx=6, pady=6)

        button(page, "Arka Plan Rengi", self.choose_background)
        button(
            page, "Geçişin İkinci Rengi",
            lambda: self.pick_design_color("color2")
        )

        self.add_section(page, "HIZLI ARKA PLANLAR")

        palette = ctk.CTkFrame(
            page, fg_color="transparent"
        )
        palette.pack(fill="x", padx=5, pady=4)

        for n, color in enumerate((
            "#FFFFFF", "#11131A", "#F4D9E5", "#DDEBFF",
            "#D8E9D5", "#F5E7C8", "#DCD5F5", "#252936"
        )):
            ctk.CTkButton(
                palette, text="", width=34, height=28,
                fg_color=color, hover_color=color,
                border_width=1, border_color="#596174",
                command=lambda c=color: self.apply_background_preset(c)
            ).grid(
                row=n // 4, column=n % 4,
                padx=3, pady=3
            )

        button(
            page, "Tüm Hücreleri Temizle",
            self.clear_all_cells
        )

        page = pages["Fotoğraf"]

        self.selected_label = label(
            page, "Hücre seçilmedi"
        )
        self.filter_menu = menu(
            page, FILTERS, self.change_filter
        )

        self.photo_zoom_slider = slider(
            page, "Yakınlaştırma", 1, 3, 1,
            self.change_photo_zoom, ".2f"
        )

        self.adjust = {}

        for key, title, start, end in (
            ("brightness", "Parlaklık", .5, 1.5),
            ("contrast", "Kontrast", .5, 1.5),
            ("color", "Doygunluk", 0, 2),
            ("sharpness", "Keskinlik", 0, 4),
            ("blur", "Bulanıklık", 0, 8)
        ):
            self.adjust[key] = slider(
                page, title, start, end, DEFAULTS[key],
                lambda v, k=key: self.set_value(k, float(v)),
                ".2f"
            )

        button(page, "90° Döndür", self.rotate_selected)
        button(page, "Yatay Çevir", self.flip_selected)
        button(page, "Kırpmayı Sıfırla", self.reset_crop)
        button(page, "Fotoğrafı Çoğalt", self.duplicate_selected_photo)
        button(page, "Ayarları Sıfırla", self.reset_selected)
        button(page, "Hücreden Kaldır", self.remove_from_cell)

        page = pages["Metin"]

        button(page, "＋ Yeni Metin", self.add_text)

        self.text_entry = ctk.CTkEntry(page)
        self.text_entry.pack(fill="x", padx=6, pady=4)

        self.text_entry.bind(
            "<KeyRelease>",
            lambda e: self.set_text(
                "text", self.text_entry.get()
            )
        )

        for event in ("<Return>", "<FocusOut>"):
            self.text_entry.bind(
                event, lambda e: self.save_history()
            )

        self.font_menu = menu(
            page, FONTS,
            lambda v: self.set_text("font", v, save=True)
        )

        self.text_switches = {
            key: switch(
                page, text,
                lambda v, k=key: self.set_text(k, v, save=True)
            )
            for key, text in (
                ("bold", "Kalın"),
                ("italic", "İtalik")
            )
        }

        self.text_slider = slider(
            page, "Yazı boyutu", 20, 200, 70,
            lambda v: self.set_text("size", int(v))
        )

        self.opacity_slider = slider(
            page, "Arka plan opaklığı", 0, 1, 0,
            lambda v: self.set_text("opacity", float(v)),
            ".2f"
        )

        button(
            page, "Yazı Rengi",
            lambda: self.pick_text_color("color")
        )
        button(
            page, "Arka Plan Rengi",
            lambda: self.pick_text_color("bg")
        )
        button(page, "Metni Ortala", self.center_text)
        button(page, "Metni Çoğalt", self.duplicate_text)
        button(page, "Öne Getir", lambda: self.order_text(True))
        button(page, "Arkaya Gönder", lambda: self.order_text(False))
        button(page, "Metni Sil", self.delete_text)

        self.layer_list = tk.Frame(
            pages["Katman"], bg=PANEL
        )
        self.layer_list.pack(fill="x")

    def add_section(self, parent, title):
        ctk.CTkFrame(
            parent, height=1, fg_color="#343B4C"
        ).pack(fill="x", padx=12, pady=12)

        ctk.CTkLabel(
            parent, text=title,
            text_color=MUTED,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", padx=12)

    def create_statusbar(self):
        bottom = ctk.CTkFrame(
            self, height=32, fg_color=PANEL,
            corner_radius=0
        )
        bottom.grid(
            row=2, column=0, columnspan=3, sticky="ew"
        )

        self.status = ctk.CTkLabel(
            bottom,
            text=(
                "Hazır  |  Sürükle: yer değiştir  |  "
                "Sağ tuş: kaydır  |  Tekerlek: yakınlaştır  |  "
                "Delete: kaldır"
            ),
            text_color=MUTED,
            font=("Segoe UI", 10)
        )
        self.status.pack(side="left", padx=16)

    def update_photo_library(self):
        for widget in self.photo_list.winfo_children():
            widget.destroy()

        self.photo_count.configure(
            text=f"{len(self.photos)} fotoğraf"
        )

        for index, item in enumerate(self.photos):
            card = ctk.CTkFrame(
                self.photo_list,
                fg_color=PANEL2,
                corner_radius=10
            )
            card.grid(
                row=index // 2, column=index % 2,
                padx=4, pady=4
            )

            thumb = ImageOps.fit(
                item["image"], (192, 144)
            ).convert("RGB")

            icon = ctk.CTkLabel(
                card, text="",
                image=ctk.CTkImage(
                    thumb, size=(96, 72)
                )
            )
            icon.pack(padx=5, pady=(5, 2))

            ctk.CTkButton(
                card, text="Sil", width=96, height=20,
                fg_color="transparent",
                hover_color="#713A4B",
                command=lambda i=index: self.delete_photo(i)
            ).pack(pady=(0, 4))

            for widget in (card, icon):
                widget.bind(
                    "<ButtonPress-1>",
                    lambda e, i=index: self.start_library_drag(i)
                )
                widget.bind(
                    "<ButtonRelease-1>",
                    lambda e, i=index: self.library_drop(e, i)
                )

    def update_layers(self):
        if not hasattr(self, "layer_list"):
            return

        for widget in self.layer_list.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.layer_list,
            text="FOTOĞRAF HÜCRELERİ",
            bg_color="transparent",
            fg_color="transparent",
            text_color=MUTED
        ).pack(anchor="w", pady=(4, 3))

        for i, slot in enumerate(self.slots):
            name = (
                "Boş" if slot is None
                else self.photos[slot]["name"][:18]
            )

            ctk.CTkButton(
                self.layer_list,
                text=f"▧  Hücre {i + 1} — {name}",
                anchor="w",
                fg_color=(
                    ACCENT
                    if i == self.selected_index
                    and self.text_index is None
                    else PANEL2
                ),
                command=lambda n=i: self.select_cell(n)
            ).pack(fill="x", pady=2)

        ctk.CTkLabel(
            self.layer_list,
            text="METİN KATMANLARI",
            fg_color="transparent",
            text_color=MUTED
        ).pack(anchor="w", pady=(12, 3))

        if not self.texts:
            ctk.CTkLabel(
                self.layer_list,
                text="Henüz metin eklenmedi",
                text_color=MUTED
            ).pack(anchor="w", pady=4)

        for i, item in enumerate(self.texts):
            label = (
                item.get("text", "").strip()
                .replace("\n", " ") or "Boş metin"
            )[:22]

            ctk.CTkButton(
                self.layer_list,
                text=f"T  {i + 1}. {label}",
                anchor="w",
                fg_color=ACCENT if i == self.text_index else PANEL2,
                command=lambda n=i: self.select_text(n)
            ).pack(fill="x", pady=2)

    def update_selected_info(self):
        item = self.current_item()
        values = item or DEFAULTS
        text = "Hücre seçilmedi"

        if self.selected_index is not None:
            text = f"Hücre {self.selected_index + 1}: " + (
                item["name"][:24] if item else "Boş"
            )

        self.selected_label.configure(text=text)
        self.filter_menu.set(values["filter"])
        self.set_slider(self.photo_zoom_slider, values["zoom"])

        for key, s in self.adjust.items():
            self.set_slider(s, values[key])

    def refresh_all(self):
        self.set_slider(self.margin_slider, self.margin)
        self.set_slider(self.radius_slider, self.radius)
        self.set_slider(
            self.frame_slider, self.design["frame"]
        )

        for key, w in self.switches.items():
            w.select() if self.design[key] else w.deselect()

        self.direction_menu.set(self.design["direction"])
        self.bg_label.configure(
            text=self.bg_color, fg_color=self.bg_color
        )

        for name, size in SIZES.items():
            if size == (self.canvas_w, self.canvas_h):
                self.size_menu.set(name)

        self.update_template_buttons()
        self.update_photo_library()
        self.update_layers()
        self.update_selected_info()
        self.update_text_panel()
        self.render_collage()

    def set_status(self, text):
        self.status.configure(text=text)

    def set_slider(self, s, value):
        s.set(value)
        s.caption_label.configure(
            text=f"{s.title}: {value:{s.fmt}}"
        )

    def update_text_panel(self):
        t = self.current_text() or NEW_TEXT

        self.text_entry.delete(0, "end")

        if self.current_text():
            self.text_entry.insert(0, t["text"])

        self.font_menu.set(t["font"])

        for key, w in self.text_switches.items():
            w.select() if t[key] else w.deselect()

        self.set_slider(self.text_slider, t["size"])
        self.set_slider(self.opacity_slider, t["opacity"])


class Proje:

    def save_project(self):
        if not self.photos and not self.texts:
            messagebox.showwarning(
                "Boş Proje",
                "Kaydetmeden önce fotoğraf veya metin ekle."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".pixora",
            filetypes=[("PIXORA Projesi", "*.pixora")]
        )

        if not path:
            return

        temp_path = None

        try:
            project = self.make_snapshot()
            project["format"] = "PIXORA_STUDIO"
            project["version"] = 2
            project["photos"] = [
                dict(item) for item in project["photos"]
            ]

            with tempfile.NamedTemporaryFile(
                prefix=".pixora_",
                suffix=".tmp",
                dir=str(Path(path).resolve().parent),
                delete=False
            ) as tmp:
                temp_path = tmp.name

            with zipfile.ZipFile(
                temp_path, "w", zipfile.ZIP_DEFLATED
            ) as archive:
                for i, item in enumerate(project["photos"]):
                    image = item.pop("image")
                    buffer = io.BytesIO()
                    image.save(buffer, format="PNG")
                    item["file"] = f"images/photo_{i}.png"
                    archive.writestr(
                        item["file"], buffer.getvalue()
                    )

                archive.writestr(
                    "project.json",
                    json.dumps(
                        project, ensure_ascii=False, indent=2
                    )
                )

            os.replace(temp_path, path)
            temp_path = None
            self.set_status(
                f"Proje kaydedildi: {Path(path).name}"
            )

        except Exception as e:
            messagebox.showerror(
                "Kayıt Hatası",
                f"Proje kaydedilemedi.\n{e}"
            )

        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass

    def open_project(self):
        path = filedialog.askopenfilename(
            filetypes=[("PIXORA Projesi", "*.pixora")]
        )

        if not path:
            return

        try:
            with zipfile.ZipFile(path, "r") as archive:
                bad_member = archive.testzip()

                if bad_member:
                    raise ValueError(
                        f"Proje arşivinde bozuk dosya: {bad_member}"
                    )

                names = set(archive.namelist())

                if "project.json" not in names:
                    raise ValueError(
                        "Bu dosyada project.json bulunamadı."
                    )

                project = json.loads(
                    archive.read("project.json").decode("utf-8")
                )

                if not isinstance(project, dict):
                    raise ValueError(
                        "Proje verisi geçerli bir nesne değil."
                    )

                raw_photos = project.get("photos", [])

                if not isinstance(raw_photos, list):
                    raise ValueError("Fotoğraf listesi bozuk.")

                photos = []

                for index, raw in enumerate(raw_photos):
                    if not isinstance(raw, dict):
                        raise ValueError(
                            f"{index + 1}. fotoğraf kaydı geçersiz."
                        )

                    member = raw.get("file")

                    if (
                        not isinstance(member, str)
                        or member not in names
                    ):
                        raise ValueError(
                            f"{index + 1}. fotoğraf dosyası arşivde yok."
                        )

                    with Image.open(
                        io.BytesIO(archive.read(member))
                    ) as source:
                        source.load()
                        image = ImageOps.exif_transpose(
                            source
                        ).convert("RGBA")

                    item = {
                        **DEFAULTS,
                        **raw,
                        "image": image
                    }
                    item.pop("file", None)
                    item["name"] = str(
                        item.get("name")
                        or f"Fotoğraf {index + 1}"
                    )
                    photos.append(item)

            project["photos"] = photos
            project.setdefault("size", (1200, 900))

            self.restore_snapshot(project)
            self.tiles.clear()
            self.bases.clear()
            self.history.clear()
            self.redo_history.clear()
            self.save_history()

            self.set_status(
                f"Proje açıldı: {Path(path).name}"
            )

        except (
            OSError, ValueError, KeyError, TypeError,
            json.JSONDecodeError, zipfile.BadZipFile,
            RuntimeError
        ) as e:
            messagebox.showerror(
                "Açma Hatası",
                f"Proje açılamadı.\n{e}"
            )

    def export_image(self):
        if not self.texts and all(
            s is None for s in self.slots
        ):
            messagebox.showwarning(
                "Boş Tasarım",
                "Önce fotoğraf veya metin ekle."
            )
            return

        window = ctk.CTkToplevel(self)
        window.title("Dışa Aktar")
        window.geometry("320x300")
        window.transient(self)
        window.after(100, window.grab_set)

        quality = ctk.CTkOptionMenu(
            window, values=list(EXPORT_SCALES)
        )
        quality.set("2x Yüksek")

        kind = ctk.CTkOptionMenu(
            window, values=["PNG", "JPG", "PDF"]
        )

        clear = ctk.CTkCheckBox(
            window,
            text="Şeffaf arka plan (yalnız PNG)"
        )

        for w in (quality, kind, clear):
            w.pack(padx=30, pady=12, fill="x")

        def save():
            ext = kind.get().lower()

            path = filedialog.asksaveasfilename(
                parent=window,
                defaultextension=f".{ext}",
                filetypes=[(kind.get(), f"*.{ext}")]
            )

            if not path:
                return

            try:
                image = self.compose(
                    EXPORT_SCALES[quality.get()],
                    False,
                    transparent=(
                        ext == "png" and bool(clear.get())
                    )
                )

                options = {
                    "jpg": {"quality": 95},
                    "pdf": {"resolution": 300},
                    "png": {}
                }[ext]

                image.save(path, **options)
                window.destroy()

                self.set_status(
                    f"Dışa aktarıldı: {Path(path).name}"
                )

            except Exception as error:
                messagebox.showerror(
                    "Dışa Aktarma Hatası", str(error)
                )

        ctk.CTkButton(
            window, text="Kaydet",
            fg_color=ACCENT, command=save
        ).pack(padx=30, pady=16, fill="x")


class PixoraStudio(Arayuz, Gorsel, Proje, ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title(
            "PIXORA STUDIO 2.1 | Profesyonel Kolaj Editörü"
        )
        self.geometry("1500x920")
        self.minsize(1150, 720)
        self.configure(fg_color=BG)

        self.photos, self.slots = [], []
        self.selected_index = self.selected_photo = None
        self.canvas_box = self.preview_tk = None

        self.template = "4 Izgara"
        self.margin, self.radius = 12, 18
        self.bg_color = "#FFFFFF"
        self.zoom = 1.0

        self.history, self.redo_history = [], []
        self.max_history = 30
        self.canvas_w, self.canvas_h = 1200, 900

        self.texts, self.text_boxes = [], []
        self.text_index = self.drag_text = self.render_job = None

        self.tiles, self.bases, self.overflow = {}, {}, {}
        self.pan_moved = False
        self.design = dict(DESIGN)

        self.build_interface()
        self.change_template("4 Izgara", save=False)
        self.save_history()
        self.after(250, self.render_collage)

        for key, action in (
            ("z", self.undo),
            ("y", self.redo),
            ("o", self.add_photos),
            ("s", self.save_project),
            ("e", self.export_image),
            ("d", self.duplicate_selected_photo)
        ):
            self.bind_all(
                f"<Control-{key}>",
                lambda e, a=action: a()
            )

        self.bind_all(
            "<Control-Shift-n>",
            lambda e: self.add_text()
        )
        self.bind_all(
            "<Control-0>",
            lambda e: self.reset_view()
        )

    def save_history(self):
        state = self.make_snapshot()

        if self.history and state == self.history[-1]:
            return

        self.history.append(state)
        del self.history[:-self.max_history]
        self.redo_history.clear()

    def undo(self):
        if len(self.history) < 2:
            return

        self.redo_history.append(self.history.pop())
        self.restore_snapshot(self.history[-1])
        self.set_status("Geri alındı")

    def redo(self):
        if not self.redo_history:
            return

        self.history.append(self.redo_history.pop())
        self.restore_snapshot(self.history[-1])
        self.set_status("Yinelendi")

    def delete_photo(self, index):
        self.save_history()

        if not 0 <= index < len(self.photos):
            return

        self.photos.pop(index)

        self.slots = [
            None if s == index
            else s - 1 if s is not None and s > index
            else s
            for s in self.slots
        ]

        self.tiles.clear()
        self.bases.clear()
        self.selected_photo = self.pending = None

        self.update_photo_library()
        self.after_change()

    def change_template(self, name, save=True):
        if save:
            self.save_history()

        self.template = name
        count = TEMPLATES[name]
        self.slots = (self.slots + [None] * count)[:count]
        self.selected_index = None

        self.update_template_buttons()
        self.update_layers()
        self.update_selected_info()
        self.render_collage()

        if save:
            self.save_history()

    def get_cell_at(self, x, y):
        if not self.canvas_box:
            return None

        x0, y0, w, h = self.canvas_box
        px = (x - x0) / w * self.canvas_w
        py = (y - y0) / h * self.canvas_h

        for i, (x1, y1, x2, y2) in enumerate(
            self.get_cells(self.canvas_w, self.canvas_h)
        ):
            if x1 <= px <= x2 and y1 <= py <= y2:
                return i

        return None

    def rotate_selected(self):
        item = self.current_item()

        if item:
            self.save_history()
            self.set_value(
                "rotation",
                (item["rotation"] + 90) % 360
            )
            self.save_history()

    def change_photo_zoom(self, value):
        self.set_value("zoom", float(value))

    def remove_from_cell(self):
        if self.current_item():
            self.save_history()
            self.slots[self.selected_index] = None
            self.after_change()

    def select_cell(self, index):
        self.selected_index = index
        self.text_index = None
        self.update_layers()
        self.update_selected_info()
        self.render_collage()

    def change_margin(self, value):
        self.margin = int(value)
        self.request_render()

    def change_radius(self, value):
        self.radius = int(value)
        self.request_render()

    def choose_background(self):
        color = colorchooser.askcolor(
            color=self.bg_color
        )[1]

        if color:
            self.save_history()
            self.bg_color = color
            self.bg_label.configure(
                text=color, fg_color=color
            )
            self.render_collage()
            self.save_history()

    def apply_background_preset(self, color):
        self.save_history()
        self.bg_color = color
        self.bg_label.configure(
            text=color, fg_color=color
        )
        self.render_collage()
        self.save_history()
        self.set_status(
            f"Arka plan değiştirildi: {color}"
        )

    def clear_all_cells(self):
        if not any(
            slot is not None for slot in self.slots
        ):
            return

        if not messagebox.askyesno(
            "Hücreleri Temizle",
            "Tüm hücrelerdeki fotoğraflar kaldırılacak. "
            "Fotoğraf kitaplığı korunacak. Devam edilsin mi?"
        ):
            return

        self.save_history()
        self.slots = [None] * len(self.slots)
        self.selected_index = None
        self.pending = None
        self.after_change()
        self.set_status(
            "Tüm kolaj hücreleri temizlendi"
        )

    def duplicate_selected_photo(self):
        item = self.current_item()

        if item is None:
            self.set_status(
                "Önce fotoğraf bulunan bir hücre seç"
            )
            return

        self.save_history()

        duplicate = dict(item)
        duplicate["image"] = item["image"].copy()
        duplicate["name"] = f"Kopya - {item['name']}"

        self.photos.append(duplicate)
        new_index = len(self.photos) - 1
        self.slots[self.selected_index] = new_index

        self.selected_photo = self.pending = new_index
        self.update_photo_library()
        self.after_change()
        self.set_status("Fotoğraf çoğaltıldı")

    def center_text(self):
        item = self.current_text()

        if item is None:
            self.set_status(
                "Önce bir metin katmanı seç"
            )
            return

        self.save_history()
        item["x"], item["y"] = .5, .5
        self.render_collage()
        self.save_history()
        self.set_status(
            "Metin tuvalin ortasına taşındı"
        )

    def duplicate_text(self):
        item = self.current_text()

        if item is None:
            self.set_status(
                "Önce bir metin katmanı seç"
            )
            return

        self.save_history()
        duplicate = dict(item)
        duplicate["x"] = min(.95, duplicate["x"] + .04)
        duplicate["y"] = min(.95, duplicate["y"] + .04)

        self.texts.append(duplicate)
        self.text_index = len(self.texts) - 1

        self.update_text_panel()
        self.update_layers()
        self.render_collage()
        self.save_history()
        self.set_status("Metin katmanı çoğaltıldı")

    def select_text(self, index):
        if not 0 <= index < len(self.texts):
            return

        self.text_index = index
        self.selected_index = None
        self.update_layers()
        self.update_text_panel()
        self.render_collage()

    def reset_crop(self):
        item = self.current_item()

        if item is None:
            self.set_status(
                "Önce fotoğraf bulunan bir hücre seç"
            )
            return

        self.save_history()
        item.update(zoom=1.0, px=.5, py=.5)
        self.update_selected_info()
        self.render_collage()
        self.save_history()
        self.set_status("Fotoğraf kırpması sıfırlandı")

    def reset_view(self):
        self.zoom = 1.0

        if hasattr(self, "zoom_label"):
            self.zoom_label.configure(text="100%")

        self.render_collage()
        self.set_status("Tuval görünümü sıfırlandı")

    def change_zoom(self, amount):
        self.zoom = max(
            .25, min(2.0, self.zoom + amount)
        )
        self.zoom_label.configure(
            text=f"{round(self.zoom * 100)}%"
        )
        self.render_collage()

    def make_snapshot(self):
        return {
            "photos": [dict(p) for p in self.photos],
            "texts": [dict(t) for t in self.texts],
            "slots": list(self.slots),
            "template": self.template,
            "margin": self.margin,
            "radius": self.radius,
            "bg_color": self.bg_color,
            "design": dict(self.design),
            "size": (self.canvas_w, self.canvas_h)
        }

    def restore_snapshot(self, s):
        if not isinstance(s, dict):
            raise ValueError("Geçersiz proje verisi.")

        raw_photos = s.get("photos", [])

        if not isinstance(raw_photos, list):
            raise ValueError("Fotoğraf listesi geçersiz.")

        self.photos = []

        for raw in raw_photos:
            if (
                not isinstance(raw, dict)
                or not isinstance(raw.get("image"), Image.Image)
            ):
                raise ValueError(
                    "Projedeki bir fotoğraf verisi okunamadı."
                )

            item = {**DEFAULTS, **raw}
            item["filter"] = OLD.get(
                item.get("filter"), item.get("filter")
            )

            if item["filter"] not in FILTERS:
                item["filter"] = "Orijinal"

            item["name"] = str(
                item.get("name") or "Fotoğraf"
            )

            for key in (
                "zoom", "brightness", "contrast",
                "color", "sharpness"
            ):
                try:
                    item[key] = max(
                        .05, min(5.0, float(item[key]))
                    )
                except (TypeError, ValueError):
                    item[key] = DEFAULTS[key]

            for key in ("px", "py"):
                try:
                    item[key] = max(
                        0.0, min(1.0, float(item[key]))
                    )
                except (TypeError, ValueError):
                    item[key] = DEFAULTS[key]

            try:
                item["rotation"] = int(item["rotation"]) % 360
                item["blur"] = max(
                    0.0, min(100.0, float(item["blur"]))
                )
            except (TypeError, ValueError):
                item["rotation"], item["blur"] = 0, 0.0

            item["flip"] = bool(item["flip"])
            self.photos.append(item)

        name = OLD.get(
            s.get("template"), s.get("template")
        )

        self.template = (
            name if name in TEMPLATES else "4 Izgara"
        )

        count = TEMPLATES[self.template]
        slots = list(s.get("slots", []))[:count]

        self.slots = [
            i if isinstance(i, int)
            and 0 <= i < len(self.photos)
            else None
            for i in slots
        ] + [None] * (count - len(slots))

        try:
            size = tuple(int(v) for v in s["size"])
        except (KeyError, TypeError, ValueError):
            size = None

        self.canvas_w, self.canvas_h = (
            size if size in SIZES.values()
            else (1200, 900)
        )

        try:
            self.margin = max(
                0, min(100, int(s.get("margin", 12)))
            )
            self.radius = max(
                0, min(200, int(s.get("radius", 18)))
            )
        except (TypeError, ValueError):
            self.margin, self.radius = 12, 18

        self.bg_color = s.get("bg_color", "#FFFFFF")

        try:
            ImageColor.getrgb(self.bg_color)
        except (ValueError, TypeError):
            self.bg_color = "#FFFFFF"

        raw_design = s.get("design", {})
        self.design = (
            {**DESIGN, **raw_design}
            if isinstance(raw_design, dict)
            else dict(DESIGN)
        )

        if self.design.get("direction") not in (
            "Dikey", "Yatay", "Çapraz"
        ):
            self.design["direction"] = "Dikey"

        try:
            ImageColor.getrgb(
                self.design.get("frame_color", "#FFFFFF")
            )
            ImageColor.getrgb(
                self.design.get("color2", "#9B8AFB")
            )
        except (ValueError, TypeError):
            self.design["frame_color"] = "#FFFFFF"
            self.design["color2"] = "#9B8AFB"

        raw_texts = s.get("texts", [])

        if not isinstance(raw_texts, list):
            raw_texts = []

        self.texts = []

        for raw_text in raw_texts:
            if not isinstance(raw_text, dict):
                continue

            item = {**NEW_TEXT, **raw_text}
            item["text"] = str(item.get("text", ""))

            item["font"] = (
                item.get("font")
                if item.get("font") in FONTS
                else "Segoe UI"
            )

            try:
                item["size"] = max(
                    8, min(500, int(item["size"]))
                )
                item["opacity"] = max(
                    0.0, min(1.0, float(item["opacity"]))
                )
                item["x"] = max(
                    0.0, min(1.0, float(item["x"]))
                )
                item["y"] = max(
                    0.0, min(1.0, float(item["y"]))
                )

                ImageColor.getrgb(item["color"])
                ImageColor.getrgb(item["bg"])

            except (TypeError, ValueError):
                item.update(
                    size=70, opacity=.4, x=.5, y=.5,
                    color="#FFFFFF", bg="#000000"
                )

            self.texts.append(item)

        old = s.get("caption", {})

        if old.get("text") and "texts" not in s:
            y = {
                "Üst": .08, "Top": .08,
                "Orta": .5, "Center": .5
            }

            self.texts = [{
                **NEW_TEXT,
                "text": old["text"],
                "size": old.get("size", 70),
                "color": old.get("color", "#FFFFFF"),
                "y": y.get(old.get("place"), .92)
            }]

        self.selected_index = self.selected_photo = None
        self.pending = self.text_index = None
        self.refresh_all()

    def change_size(self, name):
        self.save_history()
        self.canvas_w, self.canvas_h = SIZES[name]
        self.render_collage()
        self.save_history()

    def auto_fill(self):
        if not self.photos:
            return

        self.save_history()
        unused = [
            i for i in range(len(self.photos))
            if i not in self.slots
        ]

        for c, slot in enumerate(self.slots):
            if slot is None and unused:
                self.slots[c] = unused.pop(0)

        self.after_change()

    def shuffle_cells(self):
        self.save_history()
        random.shuffle(self.slots)
        self.after_change()

    def after_change(self):
        self.update_layers()
        self.update_selected_info()
        self.render_collage()
        self.save_history()

    def current_item(self):
        i = self.selected_index

        if (
            i is None
            or i >= len(self.slots)
            or self.slots[i] is None
        ):
            return None

        return self.photos[self.slots[i]]

    def set_value(self, key, value):
        item = self.current_item()

        if item:
            item[key] = value
            self.request_render()

    def change_filter(self, name):
        self.save_history()
        self.set_value("filter", name)
        self.save_history()

    def flip_selected(self):
        item = self.current_item()

        if item:
            self.save_history()
            self.set_value("flip", not item["flip"])
            self.save_history()

    def reset_selected(self):
        item = self.current_item()

        if item:
            self.save_history()
            item.update(DEFAULTS)
            self.after_change()

    def add_photos(self):
        files = filedialog.askopenfilenames(
            title="Fotoğraf Seç",
            filetypes=[(
                "Görseller",
                "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.gif"
            )]
        )

        added = 0

        for file in files:
            if self.load_photo(file):
                added += 1

                if None in self.slots:
                    self.slots[
                        self.slots.index(None)
                    ] = len(self.photos) - 1

        if added:
            self.update_photo_library()
            self.after_change()
            self.set_status(
                f"{added} fotoğraf eklendi"
            )

    def select_library_photo(self, index):
        self.pending = self.selected_photo = index
        self.set_status(
            "Boş hücreye tıkla veya fotoğrafı sürükle"
        )

    def start_library_drag(self, index):
        self.select_library_photo(index)

    def library_drop(self, event, index):
        x = (
            self.winfo_pointerx()
            - self.canvas.winfo_rootx()
        )
        y = (
            self.winfo_pointery()
            - self.canvas.winfo_rooty()
        )

        cell = self.get_cell_at(x, y)

        if cell is not None:
            self.place_photo(cell, index)

    def place_photo(self, cell, index):
        self.save_history()
        self.slots[cell] = index
        self.selected_index = cell
        self.pending = None
        self.after_change()

    def canvas_press(self, event):
        self.canvas.focus_set()
        self.drag_cell = self.drag_text = None

        if not self.canvas_box:
            return

        i = self.text_at(event)
        self.text_index = i
        self.update_text_panel()

        if i is not None:
            self.update_layers()
            x, y = self.canvas_point(event)
            t = self.texts[i]

            self.drag_text = (
                t["x"] - x / self.canvas_w,
                t["y"] - y / self.canvas_h
            )

            self.render_collage()
            return

        cell = self.get_cell_at(event.x, event.y)
        self.drag_cell = self.selected_index = cell
        self.update_layers()

        if (
            cell is not None
            and self.pending is not None
            and self.slots[cell] is None
        ):
            self.place_photo(cell, self.pending)
            self.drag_cell = None
        else:
            self.update_layers()
            self.update_selected_info()
            self.render_collage()

    def canvas_motion(self, event):
        t = self.current_text()

        if self.drag_text and t:
            x, y = self.canvas_point(event)

            t["x"] = min(
                1, max(
                    0, x / self.canvas_w + self.drag_text[0]
                )
            )
            t["y"] = min(
                1, max(
                    0, y / self.canvas_h + self.drag_text[1]
                )
            )

            self.request_render()

        elif self.drag_cell is not None:
            self.canvas.configure(cursor="fleur")

    def canvas_release(self, event):
        source, self.drag_cell = self.drag_cell, None
        self.canvas.configure(cursor="")

        if self.drag_text:
            self.drag_text = None
            self.render_collage()
            self.save_history()
            return

        cell = self.get_cell_at(event.x, event.y)

        if source is None or cell is None:
            return

        if source == cell:
            if self.slots[cell] is None:
                self.add_to_cell(cell)
            return

        self.slots[source], self.slots[cell] = (
            self.slots[cell], self.slots[source]
        )

        self.selected_index = cell
        self.after_change()

    def pan_press(self, event):
        self.pan_start = self.pan_origin = (
            event.x, event.y
        )
        self.pan_moved = False

        if self.canvas_box:
            self.text_index = self.text_at(event)
            self.selected_index = self.get_cell_at(
                event.x, event.y
            )

            self.update_layers()
            self.update_selected_info()
            self.update_text_panel()
            self.render_collage()

    def pan_motion(self, event):
        if not self.pan_start:
            return

        if (
            abs(event.x - self.pan_origin[0])
            + abs(event.y - self.pan_origin[1]) > 4
        ):
            self.pan_moved = True

        item = self.current_item()

        if (
            not item
            or not self.pan_moved
            or self.text_index is not None
        ):
            return

        dx = event.x - self.pan_start[0]
        dy = event.y - self.pan_start[1]
        self.pan_start = (event.x, event.y)

        over_x, over_y = self.overflow.get(
            self.selected_index, (0, 0)
        )

        if over_x > 0:
            item["px"] = min(
                1, max(0, item["px"] - dx / over_x)
            )

        if over_y > 0:
            item["py"] = min(
                1, max(0, item["py"] - dy / over_y)
            )

        self.request_render()

    def wheel_zoom(self, event):
        cell = self.get_cell_at(event.x, event.y)

        if cell is None:
            return

        self.selected_index = cell
        item = self.current_item()

        if item:
            step = .05 if event.delta > 0 else -.05
            item["zoom"] = min(
                3, max(1, item["zoom"] + step)
            )

            self.update_selected_info()
            self.render_collage()
            self.save_history()

    def set_design(self, key, value, save=False):
        self.design[key] = value
        self.request_render()

        if save:
            self.save_history()

    def pick_design_color(self, key):
        color = colorchooser.askcolor(
            color=self.design[key]
        )[1]

        if color:
            self.set_design(key, color, save=True)

    def current_text(self):
        i = self.text_index

        return (
            None if i is None or i >= len(self.texts)
            else self.texts[i]
        )

    def add_text(self):
        self.texts.append(dict(NEW_TEXT))
        self.text_index = len(self.texts) - 1

        self.update_text_panel()
        self.update_layers()
        self.render_collage()
        self.save_history()

    def set_text(self, key, value, save=False):
        t = self.current_text()

        if t:
            t[key] = value
            self.request_render()

            if key == "text":
                self.update_layers()

            if save:
                self.save_history()

    def pick_text_color(self, key):
        t = self.current_text()

        if t:
            color = colorchooser.askcolor(
                color=t[key]
            )[1]

            if color:
                if key == "bg" and not t["opacity"]:
                    t["opacity"] = .6

                self.set_text(key, color, save=True)
                self.update_text_panel()

    def delete_text(self):
        if self.current_text():
            self.texts.pop(self.text_index)
            self.text_index = None

            self.update_text_panel()
            self.update_layers()
            self.render_collage()
            self.save_history()

    def order_text(self, front):
        if self.current_text() is None:
            self.set_status(
                "Önce katman listesinden bir metin seç"
            )
            return

        self.save_history()
        t = self.texts.pop(self.text_index)

        self.text_index = (
            len(self.texts) if front else 0
        )

        self.texts.insert(self.text_index, t)

        self.update_text_panel()
        self.update_layers()
        self.render_collage()
        self.save_history()

    def load_photo(self, file):
        try:
            with Image.open(file) as source:
                img = ImageOps.exif_transpose(
                    source
                ).convert("RGBA").copy()

            self.photos.append({
                "image": img,
                "name": os.path.basename(file),
                **DEFAULTS
            })

            return True

        except Exception as error:
            messagebox.showwarning(
                "Görsel Hatası",
                f"{file}\n{error}"
            )
            return False

    def add_to_cell(self, cell):
        file = filedialog.askopenfilename(
            title="Fotoğraf Seç",
            filetypes=[(
                "Görseller",
                "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.gif"
            )]
        )

        if file and self.load_photo(file):
            self.update_photo_library()
            self.place_photo(
                cell, len(self.photos) - 1
            )

    def canvas_point(self, event):
        x0, y0, w, h = self.canvas_box

        return (
            (event.x - x0) / w * self.canvas_w,
            (event.y - y0) / h * self.canvas_h
        )

    def text_at(self, event):
        if not self.canvas_box:
            return None

        x, y = self.canvas_point(event)

        for i in range(
            len(self.text_boxes) - 1, -1, -1
        ):
            x1, y1, x2, y2 = self.text_boxes[i]

            if x1 <= x <= x2 and y1 <= y <= y2:
                return i

        return None

    def reset_position(self, event):
        cell = self.get_cell_at(event.x, event.y)

        if (
            cell is not None
            and self.slots[cell] is not None
            and self.text_at(event) is None
        ):
            self.selected_index = cell
            self.current_item().update(
                zoom=1.0, px=.5, py=.5
            )
            self.after_change()

    def pan_release(self, event):
        self.pan_start = None

        if self.pan_moved:
            self.render_collage()
            self.save_history()
            return

        menu = tk.Menu(self, tearoff=0)
        cell = self.selected_index

        if self.text_index is not None:
            menu.add_command(
                label="Öne getir",
                command=lambda: self.order_text(True)
            )
            menu.add_command(
                label="Arkaya gönder",
                command=lambda: self.order_text(False)
            )
            menu.add_command(
                label="Metni sil",
                command=self.delete_text
            )

        elif cell is None:
            return

        elif self.slots[cell] is None:
            menu.add_command(
                label="Bu hücreye fotoğraf ekle",
                command=lambda: self.add_to_cell(cell)
            )

        else:
            menu.add_command(
                label="Fotoğrafı değiştir",
                command=lambda: self.add_to_cell(cell)
            )
            menu.add_command(
                label="Hücreyi temizle",
                command=self.remove_from_cell
            )

        try:
            menu.tk_popup(
                event.x_root, event.y_root
            )
        finally:
            menu.grab_release()


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    PixoraStudio().mainloop()