"""Verify that the offline gallery uses the scored images and preserves separate tasks."""

import json

from .gallery import OUT, script


def test_catalog_matches_saved_results() -> None:
    """Keep local paths, prediction coverage and the shipped index in sync."""
    content = script()
    assert OUT.read_text(encoding="utf-8") == content
    data = json.loads(content.split("const captures = ", 1)[1].rstrip(";\n"))
    for game, results in data.items():
        for frame in results["frames"]:
            assert (OUT.parents[2] / game / "images" / frame["file"]).is_file()
            assert ("scores" in frame) == (frame["split"] in ("test", "confirmation"))
    frames = data["red_dead_redemption_2"]["frames"]
    wheel = next(item for item in frames if item["file"] == "rmenu04-001.jpg")
    assert wheel["scores"][1]["equipment"][0] == "unknown"
    assert wheel["scores"][1]["menu"][0] == "open"
