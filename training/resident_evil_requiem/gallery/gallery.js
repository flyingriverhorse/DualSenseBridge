"use strict";

const byId = id => document.getElementById(id);
const { frames, weapons, shortcutRegion, hudRegion } = dataset;
const scene = byId("scene");
const timeline = byId("timeline");
const effects = {
  gun_semi: "Short click", gun_heavy: "Heavy break",
  gun_auto: "Rapid vibration", gun_old: "Firm pull", off: "Normal triggers"
};
let mode = "both";
let timer;
timeline.max = frames.length - 1;

function placeBox(box, [x, y, w, h]) {
  Object.assign(box.style, {
    left: x * 100 + "%", top: y * 100 + "%", width: w * 100 + "%", height: h * 100 + "%"
  });
}
placeBox(byId("shortcutBox"), shortcutRegion);
placeBox(byId("hudBox"), hudRegion);
byId("regions").onchange = e => scene.parentElement.classList.toggle("unmarked", !e.target.checked);
const crop = byId("crop");
scene.onload = () => {
  const pixels = hudRegion.map((v, i) => Math.round(v * (i % 2 ? scene.naturalHeight : scene.naturalWidth)));
  crop.getContext("2d").drawImage(scene, ...pixels, 0, 0, crop.width, crop.height);
};

function explain(frame, result) {
  if (result.waiting) return "The shortcut just changed. The previous weapon can still appear beside the ammo count for 650 ms.";
  if (!result.item) return "Waiting for a stable weapon match. Triggers stay at their default setting.";
  if (result.status.startsWith("Shortcut HUD")) {
    if (!frame.shortcut) return "The shortcut has faded. The last confirmed choice remains active.";
    return "Two matching shortcut readings selected this effect.";
  }
  if (result.status.startsWith("Last HUD icon")) {
    return frame.hud ? "The equipped icon has changed. Its new reading must stay stable before the effect changes."
      : "The HUD has faded. The last confirmed effect stays active.";
  }
  return "The equipped weapon beside the ammo count confirms this effect.";
}

function render() {
  const index = Number(timeline.value);
  const frame = frames[index];
  const result = dataset.decisions[frame.results[mode]];
  const preset = result.item?.preset || "off";
  if (scene.getAttribute("src") !== "../screenshots/" + frame.image) {
    crop.getContext("2d").clearRect(0, 0, crop.width, crop.height);
    scene.src = "../screenshots/" + frame.image;
  }
  byId("time").textContent = frame.time.toFixed(2) + " s";
  timeline.setAttribute("aria-valuetext", "Frame " + (index + 1) + " of " + frames.length + ", " + byId("time").textContent);
  byId("prev").disabled = index === 0;
  byId("next").disabled = index === frames.length - 1;
  byId("active").textContent = result.item?.name || "Base profile";
  byId("effect").textContent = effects[preset] + " · " + preset;
  byId("reason").textContent = explain(frame, result);
  byId("shortcutName").textContent = frame.shortcut || (frame.position ? "Unknown icon" : "No highlight");
  byId("shortcutScore").textContent = frame.position
    ? frame.position + " · " + frame.correlation.toFixed(3) + " match" : "No selected tile";
  byId("tile").hidden = !frame.tile;
  if (frame.tile) byId("tile").src = frame.tile;
  byId("hudName").textContent = frame.hud || "No match";
  byId("hudScore").textContent = frame.hud
    ? (100 * frame.confidence).toFixed(1) + "% CNN" + (result.waiting ? " · on hold" : "") : "No confirmed icon";
  byId("shortcutReading").classList.toggle("off", mode === "hud");
  byId("hudReading").classList.toggle("off", mode === "shortcut");
  byId("shortcutBox").hidden = mode === "hud";
  byId("hudBox").hidden = mode === "shortcut";
  for (const jump of byId("moments").children) {
    jump.setAttribute("aria-pressed", Number(jump.value) === index);
  }
}

function pause() {
  clearInterval(timer);
  timer = null;
  byId("play").textContent = "▶";
  byId("play").setAttribute("aria-label", "Play in slow motion");
}
function seek(index) {
  pause();
  timeline.value = index;
  render();
}
byId("play").onclick = () => {
  if (timer) return pause();
  if (timeline.value === timeline.max) seek(0);
  byId("play").textContent = "Ⅱ";
  byId("play").setAttribute("aria-label", "Pause");
  timer = setInterval(() => {
    timeline.stepUp();
    render();
    if (timeline.value === timeline.max) pause();
  }, 400);
};
byId("prev").onclick = () => seek(Number(timeline.value) - 1);
byId("next").onclick = () => seek(Number(timeline.value) + 1);
timeline.oninput = () => seek(timeline.value);
document.addEventListener("keydown", event => {
  if (byId("replay").hidden || event.target === timeline || event.altKey || event.ctrlKey) return;
  if (event.key === "ArrowLeft") byId("prev").click();
  if (event.key === "ArrowRight") byId("next").click();
});
for (const button of document.querySelectorAll("[data-mode]")) {
  button.onclick = () => {
    mode = button.dataset.mode;
    for (const other of button.parentElement.children) other.setAttribute("aria-pressed", button === other);
    render();
  };
}
for (const [index, title] of [[0,"Start"], [6,"Old icon"], [13,"Gal selected"], [22,"Confirmed"], [41,"HUD hidden"]]) {
  const jump = document.createElement("button");
  jump.value = index;
  jump.textContent = title;
  jump.onclick = () => seek(index);
  byId("moments").append(jump);
}

function picture(src, alt) {
  const image = new Image();
  image.src = src;
  image.alt = alt;
  return image;
}
for (const preset of new Set(weapons.map(weapon => weapon.preset))) {
  byId("filter").add(new Option(effects[preset], preset));
}
function filterLibrary() {
  const search = byId("search").value.trim().toLowerCase();
  const filter = byId("filter").value;
  const rows = byId("rows");
  rows.replaceChildren();
  for (const weapon of weapons) {
    if (!weapon.name.toLowerCase().includes(search)) continue;
    if (filter !== "all" && weapon.preset !== filter) continue;
    const row = rows.insertRow();
    row.insertCell().textContent = weapon.name;
    row.insertCell().append(picture(weapon.input, "Equipped edge map"));
    const shortcuts = row.insertCell();
    for (const tile of weapon.tiles) shortcuts.append(picture(tile, "Shortcut example"));
    if (!weapon.tiles.length) shortcuts.textContent = "— HUD only";
    const effect = row.insertCell();
    const code = document.createElement("small");
    code.textContent = weapon.preset;
    effect.append(effects[weapon.preset], code);
  }
  byId("count").textContent = rows.children.length + " of " + weapons.length;
}
byId("search").oninput = byId("filter").onchange = filterLibrary;
function showView() {
  pause();
  const library = location.hash === "#weapons";
  byId("library").hidden = !library;
  byId("replay").hidden = library;
  byId("showWeapons").setAttribute("aria-pressed", library);
  byId("swap").setAttribute("aria-pressed", !library);
  if (library) filterLibrary();
  else render();
}
byId("swap").onclick = () => { location.hash = "swap-view"; };
byId("showWeapons").onclick = () => { location.hash = "weapons"; };
window.onhashchange = showView;
showView();
