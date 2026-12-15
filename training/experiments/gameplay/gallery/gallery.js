"use strict";

const $ = id => document.getElementById(id);
const names = {map:"Held map", open:"Open", closed:"Closed", bag:"Bag", book:"Book"};
const label = (name, value) => names[value] || (name === "equipment" ? "No map" : "No prompt");
const question = {equipment:"Held map", menu:"Menu", hud:"HUD prompt"};
const target = value => !["unknown", "closed"].includes(value);
let game = "metro_exodus";
let task = "equipment";
let index = 0;
let frames = [];

const path = row => "../../" + game + "/images/" + row.file;
const positive = row => target(row[task]);
const wrong = (row, run) => Boolean(row.scores && row.scores[run][task][0] !== row[task]);
const percent = score => (score * 100).toFixed(1) + "%";
const match = {
  all: () => true,
  positive,
  first: row => wrong(row, 0),
  second: row => wrong(row, 1),
  changed: row => row.scores && row.scores[0][task][0] !== row.scores[1][task][0],
};

function refresh(preferred) {
  const data = captures[game];
  if (!data.areas[task]) task = "equipment";
  for (const button of document.querySelectorAll("[data-game]")) {
    button.setAttribute("aria-pressed", String(game === button.dataset.game));
  }
  for (const button of document.querySelectorAll("[data-task]")) {
    button.hidden = !data.areas[button.dataset.task];
    button.setAttribute("aria-pressed", String(task === button.dataset.task));
  }
  const split = $("split").value;
  const labelsOnly = ["train","validation"].includes(split);
  for (const option of $("show").options) {
    option.disabled = labelsOnly && !["all","positive"].includes(option.value);
  }
  if ($("show").selectedOptions[0].disabled) $("show").value = "all";
  frames = data.frames
    .filter(row => split === "all" || row.split === split)
    .filter(match[$("show").value])
    .sort((a,b) => Number(positive(b)) - Number(positive(a)));
  const scored = frames.filter(f => f.scores);
  const count = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const stats = [count(frames.length, "frame"), count(frames.filter(positive).length, "target")];
  if (scored.length) {
    const errors = scored.filter(row => wrong(row,1)).length;
    stats.push(errors + " revised " + (errors === 1 ? "error" : "errors"));
    if (split === "all") stats.push(scored.length + " scored");
  }
  $("counts").textContent = stats.join("  ·  ");
  for (const id of ["workspace","reel","cropSwitch"]) $(id).hidden = !frames.length;
  $("empty").hidden = Boolean(frames.length);
  if (frames.length) select(Math.max(0,frames.findIndex(row => row.file === preferred)));
}

// Match the desktop's round-to-nearest-even rule for exact half pixels.
function pixel(n) {
  return n % 1 === 0.5 ? 2 * Math.round((n - 0.5) / 2) : Math.round(n);
}

function showCrop(area) {
  const image = $("image");
  const w = image.naturalWidth, h = image.naturalHeight;
  const [x,y,width,height] = area.region;
  const left = pixel(x*w), top = pixel(y*h);
  const cw = Math.min(pixel(width*w), w-left), ch = Math.min(pixel(height*h),h-top);
  const canvas = $("sample");
  canvas.width = cw;
  canvas.height = ch;
  canvas.getContext("2d").drawImage(image,left,top,cw,ch,0,0,cw,ch);
  Object.assign($("roi").style, {
    left: left/w*100+"%", top:top/h*100+"%", width:cw/w*100+"%", height:ch/h*100+"%",
  });
  $("roi").hidden = !$("overlay").checked;
  $("sample").hidden = false;
}

// Keep the gate visible even while the highlighted area belongs to an item model.
function signals(row) {
  const title = document.createElement("span");
  title.textContent = row.scores ? "Revised results" : "Reviewed labels";
  $("signals").replaceChildren(title);
  for (const key of ["menu", "equipment", "hud"]) {
    if (!captures[game].areas[key]) continue;
    const value = row.scores ? row.scores[1][key][0] : row[key];
    const field = document.createElement("span");
    const result = document.createElement("strong");
    result.textContent = label(key, value);
    result.classList.toggle("found", target(value));
    result.classList.toggle("error", value !== row[key]);
    field.append(key === "equipment" ? "In hand" : question[key], result);
    $("signals").append(field);
  }
}

function inspect(row, area) {
  signals(row);
  $("question").textContent = question[task];
  $("size").textContent = "Input " + area.size.join(" × ") + " RGB";
  $("actual").textContent = label(task, row[task]);
  $("comparison").hidden = !row.scores;
  $("decision").hidden = !row.scores;
  if (!row.scores) {
    $("note").textContent = "This frame was used for " + (row.split === "train" ? "training" : "validation")
      + ". The comparison uses reserved screenshots only.";
    return;
  }
  row.scores.forEach((result, run) => {
    const tr = $(run === 0 ? "original" : "revised");
    const [prediction, score] = result[task];
    tr.classList.toggle("wrong",wrong(row,run));
    tr.cells[1].textContent = label(task, prediction);
    tr.cells[2].textContent = percent(score);
  });
  const [first, second] = area.thresholds.map(percent);
  const thresholds = first === second ? "Threshold " + first :
    "Original threshold " + first + ", revised " + second;
  const meaning = task === "menu" ? "an open menu" : task === "equipment" ? "a held map" : "the strongest prompt";
  $("note").textContent = "Score for " + meaning + ". " + thresholds + ". " + ({
    menu: "An open menu pauses item changes. The highlighted slot has no effect.",
    equipment: "This model checks only for a map. Other held items count as no map.",
    hud: "These prompts are recorded separately and never change the effect.",
  })[task];
  const latest = row.scores[1];
  const action = latest.menu[0] === "open" ? "Pause recognition" :
    latest.runtime === "map" ? "Held map" : "Base profile";
  const outcome = document.createElement("strong");
  outcome.textContent = action;
  $("decision").replaceChildren("Revised decision ", outcome);
}

function thumbnails() {
  const limit = window.innerWidth < 570 ? 4 : window.innerWidth < 950 ? 6 : 9;
  const start = Math.max(0, Math.min(index - Math.floor(limit/2), frames.length - limit));
  const strip = $("strip");
  const buttons = frames.slice(start,start+limit).map((row, i) => {
    const position = i + start;
    const button = document.createElement("button");
    button.setAttribute("aria-current",String(index === position));
    button.classList.toggle("wrong",wrong(row,1));
    button.title = row.file + (wrong(row,1) ? " · Revised error" : "");
    const image = document.createElement("img");
    image.src = path(row);
    image.alt = "";
    const text = document.createElement("span");
    text.textContent = row.file.replace(".jpg","");
    button.append(image,text);
    button.onclick = () => {
      select(position);
      strip.querySelector("[aria-current=true]").focus({preventScroll:true});
    };
    return button;
  });
  strip.replaceChildren(...buttons);
}

function select(position) {
  if (!frames.length) return;
  index = (position + frames.length) % frames.length;
  const row = frames[index];
  const area = captures[game].areas[task];
  $("filename").textContent = row.file;
  $("image").alt = row.file + " · " + label(task, row[task]);
  $("roi").hidden = $("sample").hidden = true;
  $("image").onload = () => showCrop(area);
  $("image").src = $("local").href = path(row);
  $("bookmark").href = "#" + [game, task, row.file].join("/");
  $("source").href = row.page;
  $("source").title = new URL(row.page).hostname;
  $("position").textContent = (index+1) + " / " + frames.length;
  $("progress").style.width = (index+1)*100/frames.length + "%";
  $("next").disabled = $("prev").disabled = frames.length === 1;
  inspect(row,area);
  thumbnails();
}

$("total").textContent = Object.values(captures).reduce((n,g) => n + g.frames.length, 0) + " local frames";
for (const button of document.querySelectorAll("[data-game]")) {
  button.onclick = () => { game = button.dataset.game; refresh(); };
}
for (const button of document.querySelectorAll("[data-task]")) {
  button.onclick = () => {
    const current = frames[index];
    task = button.dataset.task;
    refresh(current?.file);
  };
}
$("split").onchange = $("show").onchange = () => refresh();
$("reset").onclick = () => { $("show").value = "all"; refresh(); };
$("overlay").onchange = () => { $("roi").hidden = !$("overlay").checked; };
$("prev").onclick = () => select(index-1);
$("next").onclick = () => select(index+1);
document.addEventListener("keydown",event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.target.tagName === "SELECT") return;
  if (["ArrowRight","ArrowLeft"].includes(event.key)) {
    event.preventDefault();
    select(index + (event.key === "ArrowRight" ? 1 : -1));
  }
});
window.addEventListener("resize",thumbnails);
function openLink() {
  const [title, view, file] = location.hash.slice(1).split("/");
  const data = Object.hasOwn(captures, title) && captures[title];
  const row = data && data.frames.find(frame => frame.file === file);
  if (!row || !Object.hasOwn(data.areas, view)) {
    refresh("mvt04-001.jpg");
    return;
  }
  game = title;
  task = view;
  $("split").value = row.split;
  $("show").value = "all";
  refresh(file);
}

window.addEventListener("hashchange", openLink);
openLink();
