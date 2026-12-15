"""Original calibration examples for UI screenshots, independent of any game or user files."""

from PIL import Image, ImageDraw


def open_wheel():
    """Draw eight selectable sectors and a contrasting sixth slot."""
    image = Image.new("RGB", (240, 240), "#273c4d")
    draw = ImageDraw.Draw(image)
    for i in range(8):
        angle = -90 + 45 * i
        draw.pieslice((4, 4, 236, 236), angle - 21.5, angle + 21.5,
                      fill="#ffb532" if i == 5 else "#172431", outline="#c1d9e7", width=2)
    draw.ellipse((64, 64, 176, 176), fill="#10212e", outline="#a4bdcc", width=2)
    draw.ellipse((97, 97, 143, 143), outline="#ffb532", width=2)
    draw.polygon([(120, 84), (128, 120), (120, 115), (112, 120)], fill="#98ead8")
    draw.polygon([(120, 156), (128, 120), (120, 125), (112, 120)], fill="#d2e0e5")
    return image


def scanner():
    """Draw a small screen with a detailed instrument panel for first-person matching."""
    image = Image.new("RGB", (380, 250), "#24333a")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 21, 358, 229), radius=25, fill="#192530", outline="#90abba", width=6)
    draw.rounded_rectangle((46, 44, 248, 204), radius=12, fill="#0b262c", outline="#69a699", width=2)
    for radius in (22, 43, 65):
        draw.ellipse((147 - radius, 124 - radius, 147 + radius, 124 + radius), outline="#4b9e8d", width=2)
    draw.line((147, 54, 147, 195), fill="#5bb29f", width=2)
    draw.line((58, 124, 234, 124), fill="#5bb29f", width=2)
    draw.line((147, 124, 189, 76), fill="#90ffe5", width=4)
    for x, y in ((110, 110), (169, 105), (164, 149), (117, 168)):
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#e1fff7")
    for x in (267, 303):
        for i in range(4):
            y = 55 + i * 36
            draw.rounded_rectangle((x, y, x + 24, y + 22), radius=4, outline="#a9c2ce", width=2,
                                   fill="#ffb532" if i == 1 and x == 267 else "#425766")
    return image


def visual_examples(tab, capture):
    """Populate only temporary dialogs and show their actual detector previews."""
    tab.open_game("007firstlight.exe")
    capture(tab.winfo_toplevel(), "feedback")
    areas = tab.configure_visual("hud")
    areas.name.set("Left")
    areas.add_area((.02, .76, .28, .23))
    capture(areas, "feedback-areas")
    areas.destroy()
    tab.open_game("example.exe")
    view = tab.configure_visual("equipment")
    view.use_crop(scanner(), (.55, .6, .4, .3))
    view.name.set("Scanner")
    view.preset.set("investigate")
    view.add_button.invoke()
    capture(view, "feedback-view")
    view.destroy()
    wheel = tab.configure_visual("radial")
    wheel.use_crop(open_wheel(), (.29, .125, .42, .75))
    wheel.slots = ["light_all", "charge_hold", None, "bow", "off", "investigate", "racing", "light_all"]
    wheel.resize()
    wheel.check()
    capture(wheel, "feedback-wheel")
    wheel.destroy()
