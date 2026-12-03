import { createZblControls, ZblWeeklySchedulePanel } from "./panel.js";

const revision = new URL(import.meta.url).pathname.split("/").at(-2);
if (!/^[0-9a-f]{64}$/.test(revision)) throw new Error("unverified_panel");
const editorTag = "sonoff-zbl-week-" + revision;

class ZblHaPanel extends HTMLElement {
  #editor;

  /** Keep the editor in its own shadow root while inheriting the HA theme. */
  constructor() {
    super();
    this.#editor = document.createElement(editorTag);
    this.attachShadow({ mode: "open" }).append(this.#editor);
  }

  /** Bind only the three operations and device provided by the v1 Hub host. */
  set context(value) {
    if (value?.api !== 1 || typeof value.invoke !== "function") {
      this.#editor.controls = undefined;
      return;
    }
    this.#editor.controls = createZblControls(({ type, device_id, ...fields }) => {
      if (device_id !== value.deviceId) throw new Error("device_unavailable");
      return value.invoke(type.split("/").at(-1), fields);
    }, value.deviceId);
  }
}

customElements.define(editorTag, class extends ZblWeeklySchedulePanel {});
customElements.define("sonoff-hub-device-panel-" + revision, ZblHaPanel);
