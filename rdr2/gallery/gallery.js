"use strict";

const $ = id => document.getElementById(id);
const views = {
  full: "Full frame", left_cut: "Left cut", right_cut: "Right cut",
  top_cut: "Top cut", centered: "Centered"
};
const title = value => value ? value[0].toUpperCase() + value.slice(1) : "None";
const percent = new Intl.NumberFormat("en-US", {style: "percent", maximumFractionDigits: 2});
const wrong = row => row.label !== row.decision;
const modes = {
  full: dataset.items.filter(row => row.view === "full"),
  partial: dataset.items.filter(row => row.view !== "full"),
  errors: dataset.items.filter(wrong)
};
const byFrame = new Map();
for (const row of dataset.items) {
  if (!byFrame.has(row.file)) byFrame.set(row.file, []);
  byFrame.get(row.file).push(row);
}
const initial = "wheel-i001";
let mode = "full";
let rows = [];
let index = 0;

function showFrame(row) {
  const full = $("scene");
  const zoom = $("detail");
  const [x, y, w, h] = row.box;
  const path = "../screenshots/" + row.file;
  const outline = $("outline");
  outline.hidden = true;
  full.onload = () => {
    const width = full.naturalWidth;
    const height = full.naturalHeight;
    outline.style.left = 100 * x / width + "%";
    outline.style.top = 100 * y / height + "%";
    outline.style.width = 100 * w / width + "%";
    outline.style.height = 100 * h / height + "%";
    outline.hidden = false;
    zoom.parentElement.style.aspectRatio = w + " / " + h;
    zoom.style.width = 100 * width / w + "%";
    zoom.style.left = -100 * x / w + "%";
    zoom.style.top = -100 * y / h + "%";
    $("size").textContent = width + " × " + height + " px";
  };
  full.src = zoom.src = $("open").href = path;
  full.alt = "RDR2 gameplay frame " + row.file;
  $("source").href = row.source;
  $("source").textContent = new URL(row.source).hostname + " ↗";
  $("rgb").src = $("png").href = "../images/" + row.input;
  $("cropInfo").textContent = "Crop · " + w + " × " + h + " px";
  $("frameId").textContent = title(row.split) + " / " + row.file.slice(0, -4);
  $("view").textContent = views[row.view];
  const variants = byFrame.get(row.file);
  $("variants").replaceChildren();
  if (variants.length > 1) {
    for (const other of variants) {
      const button = document.createElement("button");
      button.textContent = views[other.view];
      button.setAttribute("aria-pressed", String(other === row));
      button.classList.toggle("error", wrong(other));
      button.onclick = () => jump(other);
      $("variants").append(button);
    }
  }
}

function describe({mode, strength, start_strength, end_strength}) {
  if (strength) return title(mode) + " · strength " + strength + "/8";
  if (mode === "slope") return "Slope · " + start_strength + " → " + end_strength;
  return mode === "multi" ? "Variable resistance" : title(mode);
}

function showReplay(row) {
  $("replay").hidden = !row.trace.length;
  if (!row.trace.length) return;
  const steps = Array.from($("steps").children);
  function step(index) {
    const preset = row.trace[index];
    const effects = dataset.effects[preset];
    steps.forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
    $("active").textContent = preset;
    $("L2").textContent = describe(effects.L2);
    $("R2").textContent = describe(effects.R2);
    $("bytes").textContent = "L2  " + effects.L2.bytes + "\nR2  " + effects.R2.bytes;
  }
  steps.forEach((button, i) => button.onclick = () => step(i));
  step(steps.length - 1);
}

function showReading(row) {
  showReplay(row);
  $("label").textContent = title(row.label);
  $("decision").textContent = title(row.decision);
  $("match").textContent = wrong(row) ? "Incorrect" : "Correct";
  $("match").classList.toggle("error", wrong(row));
  $("confidence").textContent = percent.format(row.score);
  $("bar").style.width = row.score * 100 + "%";
  const full = row.view === "full";
  $("marker").hidden = !full;
  $("heading").textContent = row.heading || "No tab";
  $("menuText").hidden = !row.menu_text;
  $("menuText").textContent = "Reviewed menu text · " + row.menu_text;
  $("expected").textContent = title(row.expected);
  $("highlight").textContent = title(row.highlight);
  $("highlight").classList.toggle("error", row.highlight !== row.expected);
  $("reviewed").textContent = row.expected_preset || "None";
  $("detected").textContent = row.preset || "None";
  $("detected").classList.toggle("error", row.preset !== row.expected_preset);
  if (!full) {
    $("note").textContent = "Only visibility is tested on partial views. Select Full frame to check the marker.";
  } else if (!row.desktop_visible) {
    $("note").textContent = "The desktop detector found no open wheel. It skipped the marker check.";
  } else if (row.expected && !row.expected_preset) {
    $("note").textContent = "The paired arrows mark a mode. The direction is recorded without assigning an item preset.";
  } else {
    $("note").textContent = row.tab === "weapons"
      ? (row.calibration ? "This frame supplied an icon template. " : "") +
        "The icon suggests a trigger preset. The game’s final equipment is unconfirmed."
      : "This tab can show a red arc. The reader only follows the Weapons tab.";
  }
}

function selectRow(at) {
  if (!rows.length) return;
  const strip = $("strip");
  strip.children[index]?.setAttribute("aria-pressed", "false");
  index = (at + rows.length) % rows.length;
  const row = rows[index];
  showFrame(row);
  showReading(row);
  const link = new URL(location.href);
  link.hash = row.id;
  history.replaceState(null, "", link);
  $("position").textContent = (index + 1) + " / " + rows.length;
  $("prev").disabled = $("next").disabled = rows.length < 2;
  const selected = strip.children[index];
  selected.setAttribute("aria-pressed", "true");
  const a = selected.getBoundingClientRect();
  const b = strip.getBoundingClientRect();
  if (a.left < b.left || a.right > b.right) {
    strip.scrollLeft += a.left - b.left - (b.width - a.width) / 2;
  }
}

function filter(preferred) {
  for (const button of $("modes").children) {
    button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
  }
  const split = $("split").value;
  const label = $("group").value;
  rows = modes[mode].filter(row =>
    (!split || split === row.split) &&
    (!label || label === row.label || label === row.tab || label === row.expected_preset ||
      label === row.menu_text)
  );
  $("blank").hidden = rows.length > 0;
  $("viewer").hidden = rows.length === 0;
  const buttons = document.createDocumentFragment();
  rows.forEach((row, i) => {
    const button = document.createElement("button");
    button.title = [row.file, views[row.view], title(row.label), title(row.split)].join(" · ");
    button.setAttribute("aria-label", button.title + (wrong(row) ? " · Incorrect" : " · Correct"));
    button.setAttribute("aria-pressed", "false");
    button.classList.toggle("bad", wrong(row));
    const img = document.createElement("img");
    img.loading = "lazy";
    img.src = "../images/" + row.input;
    img.alt = "";
    const text = document.createElement("span");
    text.textContent = row.file.slice(0, -4);
    button.append(img, text);
    if (row.view !== "full") {
      const view = document.createElement("span");
      view.textContent = views[row.view];
      button.append(view);
    }
    button.onclick = () => selectRow(i);
    buttons.append(button);
  });
  $("strip").replaceChildren(buttons);
  $("strip").scrollLeft = 0;
  selectRow(Math.max(0, rows.indexOf(preferred)));
}

function jump(row) {
  mode = row.view === "full" ? "full" : "partial";
  filter(row);
}

document.documentElement.style.setProperty("--minimum", 100 * dataset.minimum + "%");
$("rule").textContent = "Open score · threshold " + percent.format(dataset.minimum);
const heldOut = modes.full.filter(row => !["train", "validation"].includes(row.split));
$("totalScore").textContent = heldOut.filter(row => !wrong(row)).length + " / " + heldOut.length;
$("scoreLabel").textContent = "correct wheel visibility · full test frames";
$("closed").href = "../screenshots/" + dataset.closed;
const presets = document.createElement("optgroup");
const byName = new Intl.Collator("en", {numeric: true}).compare;
presets.label = "Reviewed preset";
for (const name of [...new Set(modes.full.map(row => row.expected_preset).filter(Boolean))].sort(byName)) {
  presets.append(new Option(name, name));
}
$("group").append(presets);
const labels = document.createElement("optgroup");
labels.label = "Reviewed menu text";
for (const name of [...new Set(modes.full.map(row => row.menu_text).filter(Boolean))].sort(byName)) {
  labels.append(new Option(name, name));
}
$("group").append(labels);
for (const button of $("modes").children) {
  const key = button.dataset.mode;
  button.querySelector("small").textContent = modes[key].length;
  button.onclick = () => { mode = key; filter(); };
}
$("split").onchange = $("group").onchange = () => filter();
$("prev").onclick = () => selectRow(index - 1);
$("next").onclick = () => selectRow(index + 1);
$("reset").onclick = $("clear").onclick = () => {
  $("split").value = $("group").value = "";
  jump(dataset.items.find(row => row.id === initial));
};
document.addEventListener("keydown", event => {
  if (event.target.tagName === "SELECT" || event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    event.preventDefault();
    selectRow(index + (event.key === "ArrowRight" ? 1 : -1));
  }
});
jump(dataset.items.find(row => row.id === location.hash.slice(1)) ||
     dataset.items.find(row => row.id === initial) || dataset.items[0]);
