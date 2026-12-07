import { createZblControls, ZblWeeklySchedulePanel } from "./panel.js";

const revision = new URL(import.meta.url).pathname.split("/").at(-2);
if (!/^[a-f0-9]{64}$/.test(revision)) throw new Error("unverified_panel");
const editorTag = "sonoff-zbl-schedule-editor-" + revision;
customElements.define(editorTag, class extends ZblWeeklySchedulePanel {});

class StandaloneZblPanel extends HTMLElement {
  #editor;
  #connection;
  #deviceId;
  #binding;

  /** Mount the existing editor inside this HA-owned panel. */
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    const style = document.createElement("style");
    style.textContent = ":host { display: block; padding: clamp(.75rem, 3vw, 2rem); }";
    this.#editor = document.createElement(editorTag);
    root.append(style, this.#editor);
  }

  /** Accept HA's native authenticated connection. */
  set hass(value) {
    this.#connection = value?.connection;
    this.#bind();
  }

  /** Accept the device selected when the administrator created this entry. */
  set panel(value) {
    this.#deviceId = value?.config?.device_id;
    this.#bind();
  }

  /** Rebind only when HA changes the connection or selected device. */
  #bind() {
    if (!this.#connection || !this.#deviceId || !this.isConnected) return;
    if (this.#binding?.connection === this.#connection && this.#binding.device === this.#deviceId) return;
    const connection = this.#connection;
    this.#editor.controls = createZblControls((message) => connection.sendMessagePromise(message), this.#deviceId, true);
    this.#binding = { connection, device: this.#deviceId };
  }

  /** Bind properties that HA assigned before insertion. */
  connectedCallback() {
    this.#bind();
  }

  /** Revoke the UI's stale drafts when leaving the native panel. */
  disconnectedCallback() {
    this.#editor.controls = undefined;
    this.#binding = undefined;
  }
}

customElements.define("sonoff-zbl-standalone-" + revision, StandaloneZblPanel);
