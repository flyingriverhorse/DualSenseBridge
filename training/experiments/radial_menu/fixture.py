"""Generate menu outlines shared by the desktop tests and offline replay."""

from PIL import Image, ImageDraw

HIGHLIGHT = "#fab532"


def wheel(slot=None, count=8, offset=0, size=240, color=HIGHLIGHT):
    """Draw a labeled test wheel. Slot zero is at the top, then clockwise."""
    image = Image.new("RGB", (240, 240), "#19392c")
    draw = ImageDraw.Draw(image)
    for i in range(count):
        angle = -90 + offset + i * 360 / count
        active = i in slot if isinstance(slot, list) else i == slot
        draw.pieslice(
            (4, 4, 236, 236),
            angle - 180 / count + 1,
            angle + 180 / count - 1,
            fill=color if active else "#20252a",
            outline="#e2e4ed",
            width=2,
        )
    draw.ellipse((66, 66, 174, 174), fill="#141922", outline="white", width=2)
    return image.resize((size, size))
