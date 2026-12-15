"""Build the offline RDR2 icon matcher from local multiwheel_weapons UI samples.

Source inventory and PNG links:
https://github.com/femga/rdr3_discoveries/tree/master/useful_info_from_rpfs/textures/inventory_items
Only the 256 x 128 wheel artwork uses this layout. Inventory thumbnails differ.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from src.games.red_dead_redemption_2 import DUAL_WIELD, locate_arc, sector_pixels

ROOT = Path(__file__).resolve().parents[1]
# Group game UI texture IDs by the controller response. Several variants use identical art.
GROUPS = {
    "gun_old": """
        pistol_volcanic repeater_carbine repeater_henry repeater_lancaster
        revolver_cattleman revolver_cattleman_john revolver_cattleman_mexican revolver_cattleman_pig
        revolver_schofield revolver_schofield_calloway revolver_schofield_golden
        rifle_boltaction rifle_springfield sniperrifle_rollingblock sniperrifle_rollingblock_exotic""",
    DUAL_WIELD: DUAL_WIELD,
    "gun_semi": """
        pistol_mauser pistol_mauser_drunk pistol_semiauto revolver_doubleaction
        revolver_doubleaction_exotic revolver_doubleaction_micah rifle_varmint""",
    "gun_heavy": """
        shotgun_doublebarrel shotgun_doublebarrel_exotic shotgun_pump shotgun_repeating
        shotgun_sawedoff shotgun_semiauto sniperrifle_carcano""",
    "bow": "bow",
    "melee_hits": "unarmed",
    "melee_light": """
        melee_knife melee_knife_bear melee_knife_civil_war melee_knife_jawbone melee_knife_john
        melee_knife_miner melee_knife_vampire thrown_throwing_knives thrown_throwing_knives_improved
        thrown_throwing_knives_poison""",
    "melee_swing": """
        melee_ancient_hatchet melee_broken_sword melee_cleaver melee_hatchet melee_hatchet_double_bit
        melee_hatchet_double_bit_rusted melee_hatchet_hewing melee_hatchet_hunter
        melee_hatchet_hunter_rusted melee_hatchet_viking melee_machete thrown_ancient_tomahawk
        thrown_tomahawk""",
    "charge_hold": "lasso thrown_dynamite thrown_molotov fishingrod",
    "light_all": "melee_davy_lantern melee_electric_lantern",
}


def slots(name):
    """The game rotates each glyph to fit its sector, mirroring the right sidearm."""
    if name == "dualwield":
        return (0,)
    if name == "unarmed":
        return (2,)
    if name.startswith(("pistol", "revolver", "shotgun_sawedoff")):
        return (0, 1, 7)
    if name.startswith(("melee_", "fishingrod")):
        return (3,)
    if name.startswith(("thrown_", "lasso")):
        return (5,)
    return (4, 6)


def variants(name, slot, glyph):
    """Allow small size differences after normalizing the marker radius."""
    angle = (2, 18, 98, 125, 10, 57, 46, -17)[slot]
    width = (50, 48, 46, 33, 36, 32, 36, 48)[slot]
    if name == "bow":
        angle, width = (18 if slot == 4 else 57), 38
    elif name == "dualwield":
        angle, width = 0, 44
    elif name == "lasso":
        width = 40
    elif name.startswith("thrown_throwing"):
        width = 26
    if slot == 1:
        glyph = glyph[:, ::-1]
    aspect = 0.4 if name in ("dualwield", "unarmed", "lasso") else 0.5
    for w in (width - 5, width, width + 5):
        h = round(w * aspect)
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), -angle, 1)
        matrix[:, 2] += [32 - w / 2, 32 - h / 2]
        grid = cv2.warpAffine(cv2.resize(glyph, (w, h)), matrix, (64, 64))
        x, y, w, h = cv2.boundingRect((grid > 20).astype(np.uint8))
        yield x - 2, y - 2, grid[y-2:y+h+2, x-2:x+w+2]


CALIBRATION = [
    ("wheel-l036", "gun_old", (20, 15, 45, 50)),
    ("wheel-m046", "bow", (20, 15, 45, 49)),
    ("rmenu04-001", "gun_heavy", (20, 8, 45, 43)),
    ("wheel-i032", "gun_semi", (18, 19, 51, 41)),
    ("wheel-i001", "gun_semi", (14, 21, 49, 45)),
    ("wheel-i004", "gun_old", (10, 17, 47, 42)),
    ("rwt03-001", "melee_swing", (17, 13, 51, 48)),
]


def build(folder):
    samples = {}
    for preset, names in GROUPS.items():
        for name in names.split():
            with Image.open(folder / f"weapon_{name}.png") as image:
                if image.size != (256, 128):
                    raise ValueError(f"Expected wheel artwork for {name}")
                rgba = np.asarray(image.convert("RGBA"), dtype=np.float32)
            luminance = rgba[:, :, 1] * rgba[:, :, 3] / 255
            glyph = cv2.resize(luminance, (40, 20), interpolation=cv2.INTER_AREA).round().astype(np.uint8)
            for slot in slots(name):
                for x, y, patch in variants(name, slot, glyph):
                    samples[f"{slot}_{x}_{y}_{len(samples)}_{preset}"] = patch

    # In some captures button prompts overlap the thin center of the highlighted icon.
    # Retain small in-game examples of those layouts, excluding the rim and item text.
    screens = ROOT / "training/games/red_dead_redemption_2/cnn/screenshots"
    for frame, preset, box in CALIBRATION:
        with Image.open(screens / f"{frame}.jpg") as image:
            left = (image.width - image.height) // 2
            arc = locate_arc(image.crop((left, 0, left + image.height, image.height)))
        x, y, right, bottom = box
        samples[f"{arc[3]}_{x}_{y}_{len(samples)}_{preset}"] = sector_pixels(*arc)[y:bottom, x:right]
    return samples


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Local directory of transparent wheel PNGs")
    args = parser.parse_args()
    np.savez_compressed(ROOT / "profiles/red_dead_redemption_2/wheel_icons.npz", **build(args.folder))
