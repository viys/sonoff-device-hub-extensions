const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const DAY_ORDER = [1, 2, 3, 4, 5, 6, 0];
const SELECTIONS = { weekdays: [1, 2, 3, 4, 5], weekend: [0, 6], all: [0, 1, 2, 3, 4, 5, 6] };

const markup = `
<style>
  :host { display: block; color: var(--primary-text-color, CanvasText); font: inherit; color-scheme: light dark; }
  [hidden] { display: none !important; }
  section { display: grid; gap: 1rem; max-width: 58rem; }
  h2, h3, p { margin: 0; } h2 { font-size: 1.36rem; } h3 { font-size: 1rem; }
  .line, .actions { display: flex; align-items: end; flex-wrap: wrap; gap: .6rem; }
  .line label, .point label { display: grid; gap: .3rem; }
  select, input, button { box-sizing: border-box; font: inherit; }
  button, select, input { min-height: 2.65rem; border: 1px solid var(--divider-color, #a9b3b8); border-radius: 6px;
    color: inherit; background: var(--card-background-color, Canvas); padding: .45rem .7rem; }
  button { cursor: pointer; } button:disabled { cursor: default; opacity: .5; }
  button:focus-visible, input:focus-visible, select:focus-visible { outline: 2px solid var(--primary-color, #14767a); outline-offset: 2px; }
  .primary { color: var(--text-primary-color, white); background: var(--primary-color, #14767a); border-color: transparent; }
  .week { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: .25rem; }
  .week button { padding: .2rem .35rem; min-width: 0; }
  .week button[aria-pressed=true] { border-color: var(--primary-color, #14767a); color: var(--primary-color, #14767a); }
  .editor { display: grid; gap: .85rem; border-block: 1px solid var(--divider-color, #a9b3b8); padding-block: .9rem; }
  .timeline { height: 1.65rem; position: relative; display: flex; border-radius: 4px; overflow: hidden;
    background: var(--divider-color, #a9b3b8); }
  .timeline span { height: 100%; background: var(--primary-color, #14767a); border-inline-start: 1px solid var(--card-background-color, Canvas); }
  .ticks { display: flex; justify-content: space-between; margin-top: .2rem; font-variant-numeric: tabular-nums; }
  .ticks, #status, #active { color: var(--secondary-text-color, color-mix(in srgb, CanvasText 70%, Canvas)); }
  #points { display: grid; gap: .45rem; }
  .point { display: grid; grid-template-columns: minmax(6.3rem, 11rem) minmax(4.6rem, 9rem) auto; gap: .55rem; align-items: end; }
  .point input { width: 100%; min-width: 0; }
  .point button { justify-self: start; }
  .confirmation { background: var(--secondary-background-color, Canvas); border-inline-start: 4px solid var(--warning-color, #b15c17);
    padding: .75rem; display: grid; gap: .65rem; }
  #activation { display: flex; gap: .55rem; align-items: center; }
  #activation input { min-height: initial; }
  @media (max-width: 38rem) { .week { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
</style>
<section aria-label="Weekly schedule">
  <h2>Weekly schedule</h2>
  <div class="line">
    <label>Schedule group <select id="group"><option value="0">Group 1</option><option value="1">Group 2</option><option value="2">Group 3</option></select></label>
    <button id="read">Read schedule</button>
    <p id="active" hidden></p>
  </div>
  <p id="status" role="status" aria-live="polite"></p>
  <div id="editor" class="editor" hidden>
    <div id="week" class="week" role="group" aria-label="Day of week"></div>
    <h3 id="day"></h3>
    <div><div id="timeline" class="timeline" aria-hidden="true"></div>
    <div class="ticks" aria-hidden="true"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div></div>
    <div id="points"></div>
    <div class="actions">
      <button id="add">Add time</button>
      <label>Copy day to <select id="copy"><option value="weekdays">Weekdays</option><option value="weekend">Weekend</option><option value="all">Every day</option></select></label>
      <button id="copyDay">Copy day</button>
    </div>
    <div class="actions"><button id="review" class="primary">Review changes</button><button id="discard">Discard changes</button></div>
  </div>
  <div id="confirmation" class="confirmation" hidden>
    <h3>Confirm schedule change</h3><p id="summary"></p>
    <label id="activation" hidden><input type="checkbox" id="consent">Activate this group on the valve before saving</label>
    <div class="actions"><button id="confirm" class="primary">Save and verify</button><button id="cancel">Cancel</button></div>
  </div>
</section>
`;

/** Check one week while preserving draft points with incomplete input locally. */
function validWeek(week) {
  return Array.isArray(week) && week.length === 7 && week.every((day) =>
    Array.isArray(day) && day.length >= 1 && day.length <= 12 && day.every((point, index) =>
      Array.isArray(point) && point.length === 2 && Number.isInteger(point[0]) && Number.isInteger(point[1]) &&
      point[0] >= 0 && point[0] <= 1439 && point[1] >= 500 && point[1] <= 3000 &&
      (index === 0 || day[index - 1][0] < point[0])));
}

/** Format an on-device minute value as an HTML time input. */
function timeLabel(minute) {
  if (!Number.isInteger(minute)) return "";
  return [Math.floor(minute / 60), minute % 60].map((value) => String(value).padStart(2, "0")).join(":");
}

/** Map known service errors to safe, actionable panel text. */
function failureText(error) {
  if (error?.code === "invalid_approval" || error?.message === "schedule_changed") {
    return "The schedule or approval changed. Read it again before saving.";
  }
  return "The valve did not confirm the schedule. Read it again before saving.";
}

/** Give the editor only the three native operations for the host-selected HA device. */
export function createZblControls(callWS, deviceId, standalone = false) {
  if (typeof callWS !== "function" || typeof deviceId !== "string" || !/^[a-zA-Z0-9_-]{1,64}$/.test(deviceId)) {
    throw new Error("device_unavailable");
  }
  const prefix = standalone ? "sonoff_zbl_schedule" : "sonoff_device_hub/zbl_schedule";
  const call = (action, fields) => callWS({ type: prefix + "/" + action, device_id: deviceId, ...fields });
  return Object.freeze({
    api: 1,
    read: (group) => call("read", { group }),
    prepare: (snapshot_id, week) => call("prepare", { snapshot_id, week }),
    approve: (approval_id, { activate }) => call("approve", { approval_id, activate }),
  });
}

export class ZblWeeklySchedulePanel extends HTMLElement {
  #controls;
  #binding = 0;
  #snapshot;
  #draft;
  #day = 1;
  #busy = false;
  #plan;
  #elements;

  /** Create the static English panel and bind its local editing actions. */
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = markup;
    this.#elements = Object.fromEntries([...root.querySelectorAll("[id]")].map((node) => [node.id, node]));
    const e = this.#elements;
    e.read.onclick = () => this.#read();
    e.group.onchange = () => this.#clear("Read the selected group to edit its schedule.");
    e.add.onclick = () => this.#addPoint();
    e.copyDay.onclick = () => this.#copyDay();
    e.review.onclick = () => this.#review();
    e.confirm.onclick = () => this.#save();
    e.cancel.onclick = () => this.#cancelPreview();
    e.consent.onchange = () => this.#sync();
    e.discard.onclick = () => this.#discard();
    this.#clear("Read the valve to edit its schedule.");
  }

  /** Bind one device's already authorized v1 operations without granting transport access. */
  set controls(value) {
    if (this.#controls === value) return;
    this.#controls = value?.api === 1 ? value : undefined;
    this.#binding += 1;
    this.#busy = false;
    this.#clear(this.#controls ? "Read the valve to edit its schedule." : "No compatible valve is available.");
  }

  /** Clear the editing baseline when the group or selected device changes. */
  #clear(message) {
    this.#snapshot = undefined;
    this.#draft = undefined;
    this.#plan = undefined;
    this.#elements.active.hidden = true;
    this.#elements.status.textContent = message;
    this.#sync();
  }

  /** Track whether the draft still matches the server-side baseline. */
  get #dirty() {
    return this.#draft !== undefined && JSON.stringify(this.#draft) !== JSON.stringify(this.#snapshot.week);
  }

  /** Keep all controls consistent while reads, edits and approvals are in progress. */
  #sync() {
    const e = this.#elements;
    const locked = this.#busy || Boolean(this.#plan);
    e.read.disabled = !this.#controls || this.#busy || this.#dirty;
    e.group.disabled = !this.#controls || locked || this.#dirty;
    e.editor.hidden = !this.#draft;
    e.confirmation.hidden = !this.#plan;
    e.activation.hidden = !this.#plan?.requires_activation;
    e.consent.disabled = this.#busy;
    e.confirm.disabled = this.#busy || Boolean(this.#plan?.requires_activation && !e.consent.checked);
    e.cancel.disabled = this.#busy;
    e.add.disabled = locked || !this.#draft || this.#draft[this.#day].length >= 12;
    e.copy.disabled = e.copyDay.disabled = locked || !this.#draft;
    e.review.disabled = locked || !this.#dirty || !validWeek(this.#draft);
    e.discard.disabled = locked || !this.#dirty;
    for (const control of e.points.querySelectorAll("input, button")) control.disabled = locked || control.dataset.onlyPoint === "true";
    for (const control of e.week.querySelectorAll("button")) control.disabled = locked;
  }

  /** Issue a read only when requested and disregard responses from old device bindings. */
  async #read() {
    const binding = this.#binding;
    this.#busy = true;
    this.#clear("Reading the valve…");
    try {
      const group = Number(this.#elements.group.value);
      const snapshot = await this.#controls.read(group);
      if (binding !== this.#binding) return;
      if (snapshot.api !== 1 || !validWeek(snapshot.week) || snapshot.group !== group ||
          !Number.isInteger(snapshot.active_group) || snapshot.active_group < 0 || snapshot.active_group > 2) {
        throw new Error("invalid_snapshot");
      }
      this.#snapshot = snapshot;
      this.#draft = structuredClone(snapshot.week);
      this.#elements.active.textContent = "Active on valve: Group " + (snapshot.active_group + 1);
      this.#elements.active.hidden = false;
      this.#elements.status.textContent = "Schedule read from the valve.";
      this.#drawDay();
    } catch (error) {
      if (binding === this.#binding) this.#clear(failureText(error));
    } finally {
      if (binding === this.#binding) { this.#busy = false; this.#sync(); }
    }
  }

  /** Render day selection, time controls, and the selected day's heating timeline. */
  #drawDay(focusDay = false) {
    const e = this.#elements;
    e.week.replaceChildren(...DAY_ORDER.map((day) => {
      const button = document.createElement("button");
      button.textContent = DAYS[day].slice(0, 3);
      button.setAttribute("aria-label", DAYS[day]);
      button.setAttribute("aria-pressed", String(day === this.#day));
      button.onclick = () => { this.#day = day; this.#drawDay(true); };
      return button;
    }));
    e.day.textContent = DAYS[this.#day];
    const points = this.#draft[this.#day];
    e.points.replaceChildren(...points.map((point, index) => {
      const row = document.createElement("div");
      row.className = "point";
      const time = document.createElement("input");
      time.type = "time";
      time.value = timeLabel(point[0]);
      const heat = document.createElement("input");
      heat.type = "number"; heat.min = "5"; heat.max = "30"; heat.step = "0.01";
      heat.value = point[1] === null ? "" : String(point[1] / 100);
      for (const [caption, control] of [["Start time", time], ["Setpoint (°C)", heat]]) {
        const label = document.createElement("label");
        label.append(caption, control);
        row.append(label);
      }
      const update = () => {
        const [hour, minute] = time.value.split(":").map(Number);
        point[0] = time.value === "" ? null : hour * 60 + minute;
        point[1] = /^\d{1,2}(\.\d{1,2})?$/.test(heat.value) ? Math.round(Number(heat.value) * 100) : null;
        this.#drawTimeline(); this.#sync();
      };
      time.oninput = heat.oninput = update;
      const remove = document.createElement("button");
      remove.textContent = "Remove";
      remove.setAttribute("aria-label", "Remove time " + (index + 1));
      remove.dataset.onlyPoint = String(points.length === 1);
      remove.onclick = () => { points.splice(index, 1); this.#drawDay(); e.add.focus(); };
      row.append(remove);
      return row;
    }));
    this.#drawTimeline();
    this.#sync();
    if (focusDay) e.week.querySelector('[aria-pressed="true"]').focus();
  }

  /** Use the timeline to show interval length and relative heating setpoint. */
  #drawTimeline() {
    const timeline = this.#elements.timeline;
    const points = this.#draft[this.#day];
    timeline.replaceChildren();
    if (!validWeek([points, points, points, points, points, points, points])) return;
    const first = document.createElement("span");
    first.style.cssText = "opacity:0; width:" + (points[0][0] / 14.4) + "%";
    timeline.append(first);
    for (const [index, [minute, heat]] of points.entries()) {
      const interval = document.createElement("span");
      interval.style.width = ((points[index + 1]?.[0] ?? 1440) - minute) / 14.4 + "%";
      interval.style.opacity = String(.25 + .75 * (heat - 500) / 2500);
      interval.title = timeLabel(minute) + " • " + (heat / 100) + " °C";
      timeline.append(interval);
    }
  }

  /** Insert a new unused minute and leave existing points intact. */
  #addPoint() {
    const points = this.#draft[this.#day];
    if (points.length >= 12 || points.some(([minute]) => !Number.isInteger(minute))) return;
    let minute = Math.min(Math.max(...points.map((point) => point[0])) + 60, 1439);
    while (points.some((point) => point[0] === minute)) minute -= 1;
    const point = [minute, points.at(-1)[1]];
    points.push(point); points.sort(([left], [right]) => left - right);
    this.#drawDay();
    this.#elements.points.children[points.indexOf(point)].querySelector("input").focus();
  }

  /** Copy only a valid day's points to the selected set of days. */
  #copyDay() {
    const day = this.#draft[this.#day];
    if (!validWeek([day, day, day, day, day, day, day])) {
      this.#elements.status.textContent = "Correct this day's times and setpoints before copying.";
      return;
    }
    for (const target of SELECTIONS[this.#elements.copy.value]) this.#draft[target] = structuredClone(day);
    this.#elements.status.textContent = "Copied to " + this.#elements.copy.selectedOptions[0].text.toLowerCase() + ".";
    this.#sync();
  }

  /** Discard local edits without sending a Zigbee request. */
  #discard() {
    this.#draft = structuredClone(this.#snapshot.week);
    this.#elements.status.textContent = "Changes discarded.";
    this.#drawDay();
  }

  /** Ask the backend for a short-lived approval tied to the exact draft. */
  async #review() {
    const binding = this.#binding;
    this.#busy = true;
    this.#sync();
    try {
      const plan = await this.#controls.prepare(this.#snapshot.snapshot_id, structuredClone(this.#draft));
      if (binding !== this.#binding) return;
      if (plan.api !== 1 || plan.group !== this.#snapshot.group || typeof plan.requires_activation !== "boolean" ||
          !plan.changed_days?.length || !plan.changed_days.every((day) => Number.isInteger(day) && day >= 0 && day < 7)) {
        throw new Error("invalid_approval");
      }
      this.#plan = plan;
      this.#elements.summary.textContent = "Group " + (plan.group + 1) + " will change on " +
        plan.changed_days.map((day) => DAYS[day]).join(", ") + ".";
      this.#elements.consent.checked = false;
    } catch (error) {
      if (binding === this.#binding) this.#clear(failureText(error));
    } finally {
      if (binding === this.#binding) {
        this.#busy = false;
        this.#sync();
        if (this.#plan) (this.#plan.requires_activation ? this.#elements.consent : this.#elements.confirm).focus();
      }
    }
  }

  /** Return from the confirmation to the unchanged local draft. */
  #cancelPreview() {
    this.#plan = undefined;
    this.#sync();
    this.#elements.review.focus();
  }

  /** Confirm once and show success only after device read-back. */
  async #save() {
    const binding = this.#binding;
    if (this.#busy || !this.#plan || (this.#plan.requires_activation && !this.#elements.consent.checked)) return;
    this.#busy = true;
    this.#elements.status.textContent = "Saving and verifying the schedule…";
    this.#sync();
    try {
      const result = await this.#controls.approve(this.#plan.approval_id, { activate: this.#plan.requires_activation });
      if (binding !== this.#binding) return;
      if (result.api === 1 && result.state === "verified") {
        this.#clear("The valve confirmed the saved schedule. Read it again to edit.");
      } else {
        this.#clear("The valve may have applied part of the change. Read the schedule again before saving.");
      }
    } catch (error) {
      if (binding === this.#binding) this.#clear(failureText(error));
    } finally {
      if (binding === this.#binding) { this.#busy = false; this.#sync(); this.#elements.read.focus(); }
    }
  }
}

if (!customElements.get("sonoff-zbl-week-panel")) {
  customElements.define("sonoff-zbl-week-panel", ZblWeeklySchedulePanel);
}
