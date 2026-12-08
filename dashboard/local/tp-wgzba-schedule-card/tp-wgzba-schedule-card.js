/*
 * tp-wgzba-schedule-card.js
 * ZHA slot-editor card for SONOFF TP-WGZBA (drives quirk schedule_* entities).
 *
 * type: custom:tp-wgzba-schedule-card
 * device_id: <HA device id>   # preferred
 * entity: climate.xxx         # optional fallback
 *
 * Derived from the MIT trv-schedule-card UX; entity contract is ZHA-native.
 */

const CARD_VERSION = "0.1.0";
const MAX_SLOTS = 12;
const T_MIN = 5;
const T_MAX = 30;
const DAY_ORDER = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const DAY_ZHA = {
  sunday: "Sunday",
  monday: "Monday",
  tuesday: "Tuesday",
  wednesday: "Wednesday",
  thursday: "Thursday",
  friday: "Friday",
  saturday: "Saturday",
};

const STR = {
  en: {
    title: "Weekly schedule",
    group: "Schedule group",
    day: "Day",
    fetch: "Fetch",
    apply: "Apply",
    fetching: "Fetching …",
    applying: "Applying …",
    slot: (n) => `Period ${n}`,
    time: "Time",
    temp: "Temp °C",
    nullTime: "NULL",
    missing: "Select a TP-WGZBA device. Schedule entities were not found on this device.",
    ed_device: "Device",
    ed_device_help: "SONOFF TP-WGZBA (ZHA) with schedule entities",
    ed_title: "Title (optional)",
    daysShort: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
  },
  zh: {
    title: "周日程",
    group: "日程组",
    day: "星期",
    fetch: "读取",
    apply: "写入",
    fetching: "读取中 …",
    applying: "写入中 …",
    slot: (n) => `时段 ${n}`,
    time: "时间",
    temp: "温度 °C",
    nullTime: "空",
    missing: "请选择带日程实体的 TP-WGZBA 设备。",
    ed_device: "设备",
    ed_device_help: "带 schedule 实体的 SONOFF TP-WGZBA（ZHA）",
    ed_title: "标题（可选）",
    daysShort: ["一", "二", "三", "四", "五", "六", "日"],
  },
};

function t(hass, key, ...args) {
  const lang = String(hass?.locale?.language || hass?.language || "en").toLowerCase();
  const pack = lang.startsWith("zh") ? STR.zh : STR.en;
  const value = pack[key] ?? STR.en[key];
  return typeof value === "function" ? value(...args) : value;
}

function entityMeta(hass, entityId) {
  return hass?.entities?.[entityId] || null;
}

function deviceIdOf(hass, entityId) {
  return entityMeta(hass, entityId)?.device_id || null;
}

function entitiesForDevice(hass, deviceId) {
  if (!hass?.entities || !deviceId) return [];
  return Object.keys(hass.entities).filter((id) => hass.entities[id].device_id === deviceId);
}

function matchKey(hass, entityId, key) {
  const meta = entityMeta(hass, entityId);
  if (meta?.translation_key === key) return true;
  const stem = entityId.split(".", 2)[1] || "";
  return stem === key || stem.endsWith(`_${key}`);
}

function findEntity(hass, deviceId, domain, key) {
  return entitiesForDevice(hass, deviceId).find(
    (id) => id.startsWith(`${domain}.`) && matchKey(hass, id, key),
  ) || null;
}

function resolveBundle(hass, config) {
  let deviceId = config.device_id || null;
  let climate = config.entity || null;
  if (!deviceId && climate) deviceId = deviceIdOf(hass, climate);
  if (!climate && deviceId) {
    climate = entitiesForDevice(hass, deviceId).find((id) => id.startsWith("climate.")) || null;
  }
  if (!deviceId) return null;
  const group = findEntity(hass, deviceId, "select", "schedule_group");
  const day = findEntity(hass, deviceId, "select", "schedule_operating_day");
  const apply = findEntity(hass, deviceId, "button", "schedule_apply");
  const fetch = findEntity(hass, deviceId, "button", "schedule_fetch");
  const times = [];
  const temps = [];
  for (let i = 1; i <= MAX_SLOTS; i += 1) {
    times.push(findEntity(hass, deviceId, "select", `schedule_period_${i}_time`));
    temps.push(findEntity(hass, deviceId, "number", `schedule_period_${i}_temp`));
  }
  if (!group || !day || !apply || !fetch || times.some((x) => !x) || temps.some((x) => !x)) {
    return { deviceId, climate, ok: false };
  }
  return { deviceId, climate, group, day, apply, fetch, times, temps, ok: true };
}

function stateOf(hass, entityId) {
  return hass?.states?.[entityId]?.state;
}

function optionsOf(hass, entityId) {
  return hass?.states?.[entityId]?.attributes?.options || [];
}

async function callService(hass, domain, service, data) {
  await hass.callService(domain, service, data);
}

function css() {
  return `
    :host { display: block; }
    ha-card { padding: 12px 14px 16px; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 8px 0; }
    .days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 6px; margin: 10px 0 14px; }
    .day {
      border: 1px solid var(--divider-color);
      background: var(--card-background-color);
      color: var(--primary-text-color);
      border-radius: 8px;
      padding: 8px 0;
      cursor: pointer;
    }
    .day[aria-pressed="true"] {
      border-color: var(--primary-color);
      background: color-mix(in srgb, var(--primary-color) 18%, transparent);
    }
    .slots { display: grid; gap: 8px; }
    .slot {
      display: grid;
      grid-template-columns: 64px 1fr 96px;
      gap: 8px;
      align-items: center;
    }
    select, input[type="number"], button {
      font: inherit;
      padding: 6px 8px;
      border-radius: 6px;
      border: 1px solid var(--divider-color);
      background: var(--card-background-color);
      color: var(--primary-text-color);
    }
    button.primary {
      background: var(--primary-color);
      color: var(--text-primary-color, #fff);
      border-color: transparent;
    }
    button:disabled { opacity: 0.55; }
    .muted { color: var(--secondary-text-color); font-size: 0.9em; }
    .err { color: var(--error-color); margin: 8px 0; }
    h3 { margin: 0 0 4px; font-size: 1.05em; }
  `;
}

class TpWgzbaScheduleCard extends HTMLElement {
  static getStubConfig(hass) {
    const climates = Object.keys(hass.states || {}).filter((id) => id.startsWith("climate."));
    for (const entity of climates) {
      const bundle = resolveBundle(hass, { entity });
      if (bundle?.ok) return { device_id: bundle.deviceId, entity };
    }
    return {};
  }

  static getConfigElement() {
    return document.createElement("tp-wgzba-schedule-card-editor");
  }

  setConfig(config) {
    this._config = { ...config };
    this._selectedDay = this._selectedDay || "monday";
    this._busy = null;
    this._error = null;
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 8;
  }

  _bundle() {
    return resolveBundle(this._hass, this._config || {});
  }

  async _setSelect(entityId, option) {
    await callService(this._hass, "select", "select_option", { entity_id: entityId, option });
  }

  async _setNumber(entityId, value) {
    await callService(this._hass, "number", "set_value", { entity_id: entityId, value });
  }

  async _press(entityId) {
    await callService(this._hass, "button", "press", { entity_id: entityId });
  }

  async _selectDay(dayKey) {
    const bundle = this._bundle();
    if (!bundle?.ok) return;
    this._selectedDay = dayKey;
    this._busy = "fetch";
    this._error = null;
    this._render();
    try {
      await this._setSelect(bundle.day, DAY_ZHA[dayKey]);
      await this._press(bundle.fetch);
    } catch (error) {
      this._error = String(error?.message || error);
    } finally {
      this._busy = null;
      this._render();
    }
  }

  async _onGroup(option) {
    const bundle = this._bundle();
    if (!bundle?.ok) return;
    this._busy = "fetch";
    this._error = null;
    this._render();
    try {
      await this._setSelect(bundle.group, option);
      await this._setSelect(bundle.day, DAY_ZHA[this._selectedDay]);
      await this._press(bundle.fetch);
    } catch (error) {
      this._error = String(error?.message || error);
    } finally {
      this._busy = null;
      this._render();
    }
  }

  async _onTime(index, option) {
    const bundle = this._bundle();
    if (!bundle?.ok) return;
    await this._setSelect(bundle.times[index], option);
  }

  async _onTemp(index, value) {
    const bundle = this._bundle();
    if (!bundle?.ok) return;
    const num = Math.min(T_MAX, Math.max(T_MIN, Number(value)));
    await this._setNumber(bundle.temps[index], num);
  }

  async _apply() {
    const bundle = this._bundle();
    if (!bundle?.ok) return;
    this._busy = "apply";
    this._error = null;
    this._render();
    try {
      await this._press(bundle.apply);
    } catch (error) {
      this._error = String(error?.message || error);
    } finally {
      this._busy = null;
      this._render();
    }
  }

  _render() {
    if (!this._hass || !this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const bundle = this._bundle();
    const title = this._config.title || t(hass, "title");

    if (!bundle?.ok) {
      this.shadowRoot.innerHTML = `
        <style>${css()}</style>
        <ha-card>
          <h3>${title}</h3>
          <p class="err">${t(hass, "missing")}</p>
        </ha-card>`;
      return;
    }

    const groupOptions = optionsOf(hass, bundle.group);
    const groupValue = stateOf(hass, bundle.group);
    const dayButtons = DAY_ORDER.map((key, index) => {
      const label = t(hass, "daysShort")[index];
      const pressed = this._selectedDay === key;
      return `<button type="button" class="day" data-day="${key}" aria-pressed="${pressed}">${label}</button>`;
    }).join("");

    const slots = bundle.times.map((timeId, index) => {
      const tempId = bundle.temps[index];
      const timeOpts = optionsOf(hass, timeId)
        .map((opt) => {
          const selected = stateOf(hass, timeId) === opt ? "selected" : "";
          const label = opt === "NULL" ? t(hass, "nullTime") : opt;
          return `<option value="${opt}" ${selected}>${label}</option>`;
        })
        .join("");
      const temp = stateOf(hass, tempId) ?? "16";
      const timeDisabled = index === 0 ? "disabled" : "";
      return `
        <div class="slot">
          <span class="muted">${t(hass, "slot", index + 1)}</span>
          <select data-time="${index}" ${timeDisabled}>${timeOpts}</select>
          <input data-temp="${index}" type="number" min="${T_MIN}" max="${T_MAX}" step="0.5" value="${temp}" />
        </div>`;
    }).join("");

    const busyFetch = this._busy === "fetch";
    const busyApply = this._busy === "apply";

    this.shadowRoot.innerHTML = `
      <style>${css()}</style>
      <ha-card>
        <h3>${title}</h3>
        <div class="row">
          <label class="muted">${t(hass, "group")}</label>
          <select data-group>
            ${groupOptions.map((opt) =>
              `<option value="${opt}" ${opt === groupValue ? "selected" : ""}>${opt}</option>`).join("")}
          </select>
          <button type="button" data-fetch ${busyFetch ? "disabled" : ""}>
            ${busyFetch ? t(hass, "fetching") : t(hass, "fetch")}
          </button>
          <button type="button" class="primary" data-apply ${busyApply ? "disabled" : ""}>
            ${busyApply ? t(hass, "applying") : t(hass, "apply")}
          </button>
        </div>
        <div class="muted">${t(hass, "day")}</div>
        <div class="days">${dayButtons}</div>
        <div class="slots">${slots}</div>
        ${this._error ? `<p class="err">${this._error}</p>` : ""}
      </ha-card>`;

    this.shadowRoot.querySelector("[data-group]")?.addEventListener("change", (ev) => {
      this._onGroup(ev.target.value);
    });
    this.shadowRoot.querySelector("[data-fetch]")?.addEventListener("click", () => {
      this._selectDay(this._selectedDay);
    });
    this.shadowRoot.querySelector("[data-apply]")?.addEventListener("click", () => this._apply());
    this.shadowRoot.querySelectorAll("[data-day]").forEach((btn) => {
      btn.addEventListener("click", () => this._selectDay(btn.getAttribute("data-day")));
    });
    this.shadowRoot.querySelectorAll("[data-time]").forEach((el) => {
      el.addEventListener("change", (ev) => this._onTime(Number(ev.target.dataset.time), ev.target.value));
    });
    this.shadowRoot.querySelectorAll("[data-temp]").forEach((el) => {
      el.addEventListener("change", (ev) => this._onTemp(Number(ev.target.dataset.temp), ev.target.value));
    });
  }
}

class TpWgzbaScheduleCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _fire() {
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config: this._config },
      bubbles: true,
      composed: true,
    }));
  }

  _render() {
    if (!this._hass) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    const hass = this._hass;
    const cfg = this._config || {};
    this.shadowRoot.innerHTML = `
      <style>
        .wrap { display: grid; gap: 12px; padding: 4px 0; }
        label { display: grid; gap: 4px; font-size: 0.9em; }
        .help { color: var(--secondary-text-color); font-size: 0.85em; }
        input { padding: 8px; border-radius: 6px; border: 1px solid var(--divider-color);
                background: var(--card-background-color); color: var(--primary-text-color); }
      </style>
      <div class="wrap">
        <label>
          <span>${t(hass, "ed_device")}</span>
          <ha-device-picker></ha-device-picker>
          <span class="help">${t(hass, "ed_device_help")}</span>
        </label>
        <label>
          <span>${t(hass, "ed_title")}</span>
          <input type="text" data-title value="${cfg.title || ""}" />
        </label>
      </div>`;

    const picker = this.shadowRoot.querySelector("ha-device-picker");
    if (picker) {
      picker.hass = hass;
      picker.value = cfg.device_id || "";
      // Prefer Zigbee/ZHA thermostats; device picker still lists all if filter unsupported.
      picker.deviceFilter = (device) => {
        const model = String(device?.model || "").toUpperCase();
        return !model || model.includes("TP-WGZBA") || model.includes("TPWGZBA");
      };
      picker.addEventListener("value-changed", (ev) => {
        const deviceId = ev.detail?.value || "";
        const next = { ...this._config };
        if (deviceId) {
          next.device_id = deviceId;
          const climate = entitiesForDevice(hass, deviceId).find((id) => id.startsWith("climate."));
          if (climate) next.entity = climate;
          else delete next.entity;
        } else {
          delete next.device_id;
          delete next.entity;
        }
        this._config = next;
        this._fire();
      });
    }
    this.shadowRoot.querySelector("[data-title]")?.addEventListener("change", (ev) => {
      const title = ev.target.value.trim();
      this._config = { ...this._config };
      if (title) this._config.title = title;
      else delete this._config.title;
      this._fire();
    });
  }
}

if (!customElements.get("tp-wgzba-schedule-card")) {
  customElements.define("tp-wgzba-schedule-card", TpWgzbaScheduleCard);
}
if (!customElements.get("tp-wgzba-schedule-card-editor")) {
  customElements.define("tp-wgzba-schedule-card-editor", TpWgzbaScheduleCardEditor);
}

window.customCards = window.customCards || [];
window.customCards.push({
  type: "tp-wgzba-schedule-card",
  name: "TP-WGZBA weekly schedule (ZHA)",
  description: "Edit SONOFF TP-WGZBA weekly schedule via ZHA slot entities",
  preview: true,
});
