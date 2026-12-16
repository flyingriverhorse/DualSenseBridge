"use strict";

const hudRoot = document.body.dataset.hud;
const $ = id => document.getElementById(id);
const groups = {
  gun_semi: "Pistol", gun_auto: "Automatic", gun_heavy: "Heavy", unknown: "Unknown"
};
const splits = {all: "All", train: "Training", validation: "Validation", test: "Test"};
const pct = n => new Intl.NumberFormat("en-US", {
  style: "percent", maximumFractionDigits: 1
}).format(n);
const test = dataset.items.filter(x => x.split === "test");
$("totalScore").textContent = test.filter(x => x.decision === x.label).length + " / " + test.length;
document.documentElement.style.setProperty("--minimum", (100 * dataset.minimum) + "%");

let split = "all";
let rows = [];
let index = 0;
let selection = null;

function draw(canvas, raw, width = 40, height = 20) {
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  const frame = ctx.createImageData(width, height);
  const bytes = atob(raw);
  for (let i = 0; i < bytes.length; i++) {
    const gray = bytes.charCodeAt(i);
    frame.data.set([gray, gray, gray, 255], i * 4);
  }
  ctx.putImageData(frame, 0, 0);
}

function showFrame(row) {
  const full = $("scene");
  const zoom = $("detail");
  const [x,y,w,h] = row.box;
  const path = hudRoot + "screenshots/" + row.file;
  $("outline").hidden = true;
  full.onload = () => {
    const width = full.naturalWidth;
    const height = full.naturalHeight;
    const outline = $("outline");
    outline.style.left = (100 * (x-4) / width) + "%";
    outline.style.top = (100 * (y-4) / height) + "%";
    outline.style.width = (100 * (w+8) / width) + "%";
    outline.style.height = (100 * (h+8) / height) + "%";
    outline.hidden = false;
    const scale = Math.max(w * 1.28, h * 2.45);
    zoom.style.width = (width / scale * 100) + "%";
    zoom.style.left = (50 - (x + w/2) * 100 / scale) + "%";
    zoom.style.top = (50 - (y + h/2) * 200 / scale) + "%";
    $("size").textContent = width + " × " + height + " px";
  };
  full.src = path;
  full.alt = "007 First Light gameplay frame " + row.id;
  zoom.src = path;
  $("open").href = path;
  $("source").href = row.source;
  $("source").textContent = row.group + " ↗";
  $("pgm").href = hudRoot + "images/" + row.id + ".pgm";
  $("cropInfo").textContent = "Crop · " + w + " × " + h + " px";
  $("threshold").textContent = "Brightness threshold " + row.level +
    "/255. White pixels show the selected shape. Gray pixels mark its resized edges.";
  $("frameId").textContent = splits[row.split] + " / " + row.id;
  draw($("grid"), row.grid);
}

function selectRow(at) {
  if (!rows.length) return;
  index = (at + rows.length) % rows.length;
  const row = rows[index];
  showFrame(row);
  const link = new URL(window.location.href);
  link.hash = row.id;
  history.replaceState(null, "", link);
  const correct = row.decision === row.label;
  $("label").textContent = groups[row.label];
  $("decision").textContent = groups[row.decision];
  $("match").textContent = correct ? "Correct" : "Incorrect";
  $("match").classList.toggle("error", !correct);
  $("confidence").textContent = pct(row.score);
  $("bar").style.width = (row.score * 100) + "%";
  $("rule").textContent = "Scores below " + pct(dataset.minimum) +
    " leave the preset unselected. The score applies to this frame only.";
  $("position").textContent = (index+1) + " / " + rows.length;
  $("prev").disabled = $("next").disabled = rows.length < 2;
  if (selection) selection.setAttribute("aria-pressed", "false");
  selection = $("strip").children[index];
  selection.setAttribute("aria-pressed", "true");
  const strip = $("strip");
  const a = selection.getBoundingClientRect();
  const b = strip.getBoundingClientRect();
  if (a.left < b.left || a.right > b.right) {
    strip.scrollLeft += a.left - b.left - (b.width - a.width)/2;
  }
}

function filter(preferred) {
  for (const button of $("splits").children) {
    button.setAttribute("aria-pressed", String(button.dataset.split === split));
  }
  rows = dataset.items.filter(row =>
    (split === "all" || row.split === split) &&
    ($("group").value === "all" || row.label === $("group").value) &&
    (!$("mistakes").checked || row.label !== row.decision)
  );
  $("blank").hidden = rows.length > 0;
  $("viewer").hidden = rows.length === 0;
  const buttons = document.createDocumentFragment();
  rows.forEach((row, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.title = groups[row.label] + " · " + splits[row.split];
    const status = row.label === row.decision ? "Correct" : "Incorrect";
    button.setAttribute("aria-label", row.id + " · " + button.title + " · " + status);
    button.setAttribute("aria-pressed", "false");
    button.classList.toggle("bad", row.label !== row.decision);
    const canvas = document.createElement("canvas");
    draw(canvas, row.grid);
    const text = document.createElement("span");
    text.textContent = row.id;
    button.append(canvas, text);
    button.addEventListener("click", () => selectRow(i));
    buttons.appendChild(button);
  });
  $("strip").replaceChildren(buttons);
  $("strip").scrollLeft = 0;
  selectRow(Math.max(0,rows.findIndex(row => row.id === preferred)));
}

for (const [key,label] of Object.entries(splits)) {
  const button = document.createElement("button");
  const count = document.createElement("small");
  count.textContent = dataset.items.filter(x => key === "all" || x.split === key).length;
  button.dataset.split = key;
  button.append(label,count);
  button.onclick = () => { split = key; filter(); };
  $("splits").appendChild(button);
}
for (const [key,label] of Object.entries({all: "All labels", ...groups})) {
  $("group").add(new Option(label,key));
}
$("group").onchange = $("mistakes").onchange = () => filter();
$("prev").onclick = () => selectRow(index-1);
$("next").onclick = () => selectRow(index+1);
$("reset").onclick = () => {
  split = "all";
  $("group").value = "all";
  $("mistakes").checked = false;
  filter("qd03-106");
};
document.addEventListener("keydown", event => {
  if ($("hudPanel").hidden || event.target.tagName === "SELECT" || event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    event.preventDefault();
    selectRow(index + (event.key === "ArrowRight" ? 1 : -1));
  }
});
