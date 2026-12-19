(() => {
  "use strict";

  const root = document.getElementById("demo");
  if (!root) return;

  const fieldset = root.querySelector("fieldset");
  const miss = document.getElementById("miss");
  const message = document.getElementById("message");
  const size = document.getElementById("size");
  const status = document.getElementById("demo-status");

  const samples = Number(root.dataset.samples);
  const cache = new Map();

  const initial = {
    sample: 0,
    miss: miss.value,
    message: message.value,
    size: size.value
  };

  let current = { ...initial };
  let busy = false;

  function controls(state) {
    miss.value = state.miss;
    message.value = state.message;
    size.value = state.size;
  }

  async function load(state) {
    const file = `${state.sample}-${state.size}.json`;

    if (!cache.has(file)) {
      const response = await fetch(root.dataset.path + file);

      if (!response.ok) {
        throw new Error(`Unable to load ${file}`);
      }

      cache.set(file, await response.json());
    }

    return cache.get(file);
  }

  function render(data, state) {
    const key = `${state.miss}:${state.message}`;
    const view = data.prices[key];

    if (!view || view.rows.length !== data.base.length) {
      throw new Error("The selected results are unavailable.");
    }

    root.querySelectorAll("[data-row]").forEach(element => {
      const i = Number(element.dataset.row);
      const row = { ...data.base[i], ...view.rows[i] };

      element.querySelectorAll("[data-field]").forEach(field => {
        const name = field.dataset.field;
        field.textContent = row[name];

        if (name === "action") {
          field.dataset.action = row[name];
        }
      });
    });

    document.getElementById("sample-label").textContent = data.label;
    document.getElementById("annual").textContent = view.annual;
    document.getElementById("comparison").textContent = view.comparison;
  }

  async function update(state) {
    if (busy) return;
    busy = true;

    fieldset.disabled = true;
    root.setAttribute("aria-busy", "true");

    try {
      const data = await load(state);
      render(data, state);
      controls(state);

      current = { ...state };
      status.textContent = "Results updated.";
    } catch (error) {
      controls(current);
      status.textContent =
        "The new results could not be loaded. The previous results are still shown.";

      console.error(error);
    } finally {
      busy = false;
      fieldset.disabled = false;
      root.removeAttribute("aria-busy");
    }
  }

  function selected() {
    return {
      sample: current.sample,
      miss: miss.value,
      message: message.value,
      size: size.value
    };
  }

  [miss, message, size].forEach(control => {
    control.addEventListener("change", () => update(selected()));
  });

  document.getElementById("next").addEventListener("click", () => {
    const state = selected();
    state.sample = (current.sample % samples) + 1;
    update(state);
  });

  document.getElementById("reset").addEventListener("click", () => {
    update({ ...initial });
  });

  fieldset.disabled = false;
})();
