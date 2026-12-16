"use strict";

const drive = dataset.chase;
const steps = drive.steps;
let step = 0;
const scoreText = value => (value * 100).toFixed(2) + "%";
$("driveModel").textContent = drive.model;
$("driveLimits").textContent = "Start ≥ " + pct(drive.enter) + " · Hold ≥ " + pct(drive.keep);
$("chasePanel").style.setProperty("--minimum", drive.enter * 100 + "%");
$("chasePanel").style.setProperty("--keep", drive.keep * 100 + "%");

function reason(row, previous) {
  if (!row.active && row.seen) return "First strong view. A second consecutive strong view will switch the triggers.";
  if (!row.active && previous?.active) return "The camera has been below the hold threshold for over a second. Normal feedback resumes.";
  if (!row.active) return "This score could sustain driving, but it falls short of the entry threshold.";
  if (!previous?.active) return "Two consecutive strong views confirmed the chase camera. The racing preset takes over.";
  if (!row.seen) return "The model missed the car. A brief grace period keeps driving feedback on.";
  return "The score clears the lower hold threshold. Driving feedback stays on.";
}

function showStep(position) {
  step = (position + steps.length) % steps.length;
  const row = steps[step];
  const item = dataset.items.find(sample => sample.id === row.id);
  const image = $("driveScene");
  $("driveBox").hidden = true;
  image.onload = () => {
    const w = image.naturalWidth, h = image.naturalHeight, side = Math.min(w, h);
    const box = $("driveBox");
    box.style.left = 100 * Math.floor((w - side) / 2) / w + "%";
    box.style.top = 100 * Math.floor((h - side) / 2) / h + "%";
    box.style.width = 100 * side / w + "%";
    box.style.height = 100 * side / h + "%";
    box.hidden = false;
    $("driveSize").textContent = "Center crop · " + side + " × " + side + " px";
  };
  image.src = "../screenshots/" + item.file;
  image.alt = "007 First Light gameplay frame " + row.id;
  $("driveOpen").href = image.src;
  $("driveId").textContent = row.id;
  $("driveSource").href = item.source;
  $("driveSource").textContent = item.group + " ↗";
  draw($("driveGrid"), row.grid, 96, 96);
  $("driveScore").textContent = scoreText(row.score);
  $("driveBar").style.width = 100 * row.score + "%";
  $("driveStatus").textContent = row.active ? "Driving · " + drive.preset : "Driving off";
  $("driveStatus").classList.toggle("active", row.active);
  $("driveReason").textContent = reason(row, steps[step - 1]);
  $("drivePosition").textContent = (step + 1) + " / " + steps.length;
  $("driveTime").textContent = row.time.toFixed(1) + " s";
  Array.from($("driveSteps").children).forEach((button, i) => button.setAttribute("aria-pressed", i === step));
  const url = new URL(location.href);
  url.hash = step ? "chase-" + (step + 1) : "chase";
  history.replaceState(null, "", url);
}

steps.forEach((row, i) => {
  const button = document.createElement("button");
  const image = document.createElement("img");
  image.alt = "";
  image.src = "../screenshots/" + dataset.items.find(item => item.id === row.id).file;
  const label = document.createElement("span");
  label.textContent = "0" + (i + 1) + " · " + (row.active ? "On" : "Off");
  button.append(image, label);
  button.onclick = () => showStep(i);
  $("driveSteps").append(button);
});

function timecode(seconds) {
  return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
}

const sections = drive.sections;
$("interval").add(new Option("All " + sections.length + " driving sections", "all"));
sections.forEach((row, i) => {
  $("interval").add(new Option(timecode(row.start_s) + " – " + timecode(row.end_s), i));
});
function compareSections() {
  const value = $("interval").value;
  const selected = value === "all" ? sections : [sections[value]];
  const first = selected[0];
  $("driveVideo").href = "https://www.youtube.com/watch?v=" + first.video_id + "&t=" + first.start_s + "s";
  for (const [model, id] of [["chase","chase"], ["nanodet","nano"]]) {
    let active = 0, total = 0, drops = 0;
    for (const row of selected) {
      // Validation used a 300 ms grid and rounded each interval boundary separately.
      const count = Math.round(row.end_s / .3) - Math.round(row.start_s / .3);
      total += count;
      active += Math.round(count * row[model + "_active_fraction"]);
      drops += Number(row[model + "_drops"]);
    }
    $(id + "Fill").style.width = 100 * active / total + "%";
    $(id + "Result").textContent = scoreText(active / total) + " · " + drops + (drops === 1 ? " drop" : " drops");
  }
}
$("interval").onchange = compareSections;
compareSections();

function showMode() {
  const hash = location.hash.slice(1);
  const match = /^chase(?:-(\d+))?$/.exec(hash);
  $("hudPanel").hidden = !!match;
  $("chasePanel").hidden = !match;
  $("chaseMode").setAttribute("aria-pressed", !!match);
  $("hudMode").setAttribute("aria-pressed", !match);
  if (match) showStep(Number(match[1] || 1) - 1);
  else filter(hash || "qd03-106");
}
$("hudMode").onclick = () => {
  if ($("hudPanel").hidden) location.hash = rows[index]?.id || "qd03-106";
};
$("chaseMode").onclick = () => {
  if ($("chasePanel").hidden) location.hash = step ? "chase-" + (step + 1) : "chase";
};
window.addEventListener("hashchange", showMode);
document.addEventListener("keydown", event => {
  if ($("chasePanel").hidden || event.target.tagName === "SELECT" || event.altKey || event.metaKey || event.ctrlKey) return;
  if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    event.preventDefault();
    showStep(step + (event.key === "ArrowRight" ? 1 : -1));
  }
});
showMode();
