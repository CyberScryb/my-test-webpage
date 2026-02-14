"""
Cover image generator using Pillow.
Creates professional-looking dark aesthetic covers in multiple size variants.
"""

import os
import textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random
import math


# Genre-specific color palettes (accent color, secondary color)
GENRE_PALETTES = {
    "Thriller": ("#c0392b", "#e74c3c"),
    "Sci-Fi": ("#2980b9", "#3498db"),
    "Mystery": ("#8e44ad", "#9b59b6"),
    "Fantasy": ("#27ae60", "#2ecc71"),
    "Horror": ("#7f0000", "#b71c1c"),
    "Romance": ("#e91e63", "#f06292"),
    "Business/Self-Help": ("#f39c12", "#f1c40f"),
}

# Cover sizes per platform
COVER_SIZES = {
    "kdp": (2560, 1600),        # KDP (landscape for wraparound, but standard ebook is portrait)
    "d2d": (1600, 2400),
    "thumbnail": (512, 800),
}

# Actually KDP standard ebook cover is 2560x1600 for print wraparound,
# but for Kindle ebook the ideal is 1600x2560 (portrait). Let's use portrait.
COVER_SIZES = {
    "kdp": (1600, 2560),
    "d2d": (1600, 2400),
    "thumbnail": (512, 800),
}


class CoverGenerator:
    def generate_covers(
        self,
        title: str,
        author: str,
        genre: str,
        output_dir: str,
    ) -> dict[str, str]:
        """Generate cover image variants for all platforms."""
        accent, secondary = GENRE_PALETTES.get(genre, ("#4a9eff", "#2196f3"))
        paths = {}

        for size_key, (width, height) in COVER_SIZES.items():
            img = self._create_cover(title, author, genre, width, height, accent, secondary)
            filename = f"cover_{size_key}.png"
            filepath = os.path.join(output_dir, filename)
            img.save(filepath, "PNG", quality=95)
            paths[size_key] = filepath

        return paths

    def _create_cover(
        self,
        title: str,
        author: str,
        genre: str,
        width: int,
        height: int,
        accent: str,
        secondary: str,
    ) -> Image.Image:
        """Create a single cover image with dark premium aesthetic."""
        img = Image.new("RGB", (width, height), "#0d0d0d")
        draw = ImageDraw.Draw(img)

        # Background design elements
        self._draw_background(draw, img, width, height, accent, secondary, genre)

        # Title
        title_font = self._get_font(size=int(width * 0.065), bold=True)
        self._draw_title(draw, title, title_font, width, height, accent)

        # Author name
        author_font = self._get_font(size=int(width * 0.03))
        self._draw_author(draw, author, author_font, width, height)

        # Genre tag
        genre_font = self._get_font(size=int(width * 0.02))
        self._draw_genre_tag(draw, genre, genre_font, width, height, accent)

        return img

    def _draw_background(self, draw, img, w, h, accent, secondary, genre):
        """Draw genre-appropriate background elements."""
        # Dark gradient overlay
        for y in range(h):
            ratio = y / h
            r = int(13 + ratio * 20)
            g = int(13 + ratio * 15)
            b = int(13 + ratio * 25)
            draw.line([(0, y), (w, y)], fill=(r, g, b))

        # Accent geometric shapes
        accent_rgb = self._hex_to_rgb(accent)
        secondary_rgb = self._hex_to_rgb(secondary)

        # Top decorative line
        draw.rectangle(
            [0, int(h * 0.12), w, int(h * 0.12) + 4],
            fill=accent,
        )

        # Bottom decorative line
        draw.rectangle(
            [0, int(h * 0.82), w, int(h * 0.82) + 4],
            fill=accent,
        )

        # Abstract shapes based on genre
        random.seed(hash(genre) + 42)

        # Scattered circles/particles
        for _ in range(30):
            x = random.randint(0, w)
            y_pos = random.randint(0, h)
            radius = random.randint(2, int(w * 0.03))
            opacity = random.randint(15, 50)
            color = (accent_rgb[0], accent_rgb[1], accent_rgb[2], opacity)
            # Since basic Pillow doesn't do alpha on RGB, simulate with darkened color
            dark_factor = opacity / 255
            c = tuple(int(v * dark_factor) for v in accent_rgb)
            draw.ellipse(
                [x - radius, y_pos - radius, x + radius, y_pos + radius],
                fill=c,
            )

        # Diagonal accent lines
        for i in range(5):
            offset = int(w * 0.15 * i)
            line_opacity = 0.05 + i * 0.01
            c = tuple(int(v * line_opacity) for v in secondary_rgb)
            draw.line(
                [(offset, 0), (offset + int(w * 0.3), h)],
                fill=c,
                width=2,
            )

        # Central large shape (genre-dependent)
        cx, cy = w // 2, int(h * 0.47)
        big_r = int(min(w, h) * 0.18)
        # Glow effect: multiple concentric circles with decreasing opacity
        for r in range(big_r, 0, -3):
            factor = (r / big_r) * 0.12
            c = tuple(int(v * factor) for v in accent_rgb)
            draw.ellipse(
                [cx - r, cy - r, cx + r, cy + r],
                fill=c,
            )

    def _draw_title(self, draw, title, font, w, h, accent):
        """Draw the book title centered on the cover."""
        # Wrap long titles
        max_chars = max(12, int(w / (font.size * 0.6))) if hasattr(font, 'size') else 15
        lines = textwrap.wrap(title.upper(), width=max_chars)

        y_start = int(h * 0.2)
        line_height = int(font.size * 1.3) if hasattr(font, 'size') else int(h * 0.08)

        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            tw = bbox[2] - bbox[0]
            x = (w - tw) // 2
            y = y_start + i * line_height

            # Shadow
            draw.text((x + 3, y + 3), line, fill="#111111", font=font)
            # Main text
            draw.text((x, y), line, fill="#ffffff", font=font)

    def _draw_author(self, draw, author, font, w, h):
        """Draw the author name at the bottom."""
        text = f"by {author}"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (w - tw) // 2
        y = int(h * 0.85)
        draw.text((x, y), text, fill="#b0b0b0", font=font)

    def _draw_genre_tag(self, draw, genre, font, w, h, accent):
        """Draw a small genre tag near the top."""
        text = f"A {genre} Novel"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        x = (w - tw) // 2
        y = int(h * 0.14)

        # Tag background
        pad = 10
        draw.rounded_rectangle(
            [x - pad, y - pad // 2, x + tw + pad, y + th + pad // 2],
            radius=6,
            fill="#1a1a1a",
            outline=accent,
            width=2,
        )
        draw.text((x, y), text, fill="#c0c0c0", font=font)

    def _get_font(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        """Try to load a system font, fall back to default."""
        font_paths = [
            # Linux common paths
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf",
            # macOS
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
        ]
        for path in font_paths:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except (OSError, IOError):
                    continue
        return ImageFont.load_default()

    @staticmethod
    def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
        """Convert hex color string to RGB tuple."""
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
