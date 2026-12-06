(function () {
  "use strict";
  var script = document.currentScript;
  if (!script) return;
  var widgetId = script.dataset.widgetId;
  var apiBase = script.dataset.apiBase;
  if (!widgetId || !apiBase) return;

  var mount = document.createElement("div");
  mount.id = "flyrank-widget-" + widgetId;
  script.parentNode.insertBefore(mount, script.nextSibling);
  var root = mount.attachShadow ? mount.attachShadow({ mode: "open" }) : mount;
  var style = document.createElement("style");
  style.textContent = ":host{all:initial}.fw-card{font:14px/1.5 system-ui,sans-serif;max-width:360px;padding:20px;border:1px solid #d7dce3;border-radius:14px;background:#fff;color:#172033;box-shadow:0 8px 26px #15233a12}.fw-card h3{font-size:18px;margin:0 0 6px}.fw-card p{margin:0 0 14px;color:#5b6472}.fw-field{display:block;margin:12px 0}.fw-field span{display:block;font-weight:600;margin-bottom:5px}.fw-field input,.fw-field textarea{box-sizing:border-box;width:100%;padding:10px 11px;border:1px solid #cbd2dc;border-radius:8px;font:inherit}.fw-card button{padding:10px 16px;border:0;border-radius:8px;background:#243b67;color:#fff;font:600 14px system-ui;cursor:pointer}.fw-card button:disabled{opacity:.6;cursor:wait}.fw-status{min-height:22px;margin-top:10px;color:#334155}.fw-hp{position:absolute!important;left:-10000px!important;top:auto!important;width:1px!important;height:1px!important;overflow:hidden!important}";
  root.appendChild(style);

  function showError(message) {
    var card = root.querySelector(".fw-card");
    if (!card) {
      card = document.createElement("div");
      card.className = "fw-card";
      root.appendChild(card);
    }
    var status = document.createElement("div");
    status.className = "fw-status";
    status.textContent = message;
    card.appendChild(status);
  }

  fetch(apiBase + "/api/v1/public/widgets/" + encodeURIComponent(widgetId) + "/config", { mode: "cors", credentials: "omit" })
    .then(function (response) {
      if (!response.ok) throw new Error("This widget is unavailable.");
      return response.json();
    })
    .then(function (config) {
      var card = document.createElement("section");
      card.className = "fw-card";
      var title = document.createElement("h3");
      title.textContent = config.title;
      card.appendChild(title);
      if (config.description) {
        var description = document.createElement("p");
        description.textContent = config.description;
        card.appendChild(description);
      }
      var form = document.createElement("form");
      var inputs = {};
      (config.fields || []).forEach(function (field) {
        var label = document.createElement("label");
        label.className = "fw-field";
        var caption = document.createElement("span");
        caption.textContent = field.label + (field.required ? " *" : "");
        label.appendChild(caption);
        var input = field.type === "textarea" ? document.createElement("textarea") : document.createElement("input");
        input.name = field.key;
        input.required = !!field.required;
        if (field.type !== "textarea") input.type = field.type === "email" ? "email" : field.type === "tel" ? "tel" : "text";
        label.appendChild(input);
        form.appendChild(label);
        inputs[field.key] = input;
      });
      var honeyLabel = document.createElement("label");
      honeyLabel.className = "fw-hp";
      honeyLabel.setAttribute("aria-hidden", "true");
      honeyLabel.textContent = "Leave this field empty";
      var honey = document.createElement("input");
      honey.name = "website";
      honey.type = "text";
      honey.tabIndex = -1;
      honey.autocomplete = "off";
      honeyLabel.appendChild(honey);
      form.appendChild(honeyLabel);

      var button = document.createElement("button");
      button.type = "submit";
      button.textContent = config.button_text || "Submit";
      form.appendChild(button);
      var status = document.createElement("div");
      status.className = "fw-status";
      status.setAttribute("role", "status");
      status.setAttribute("aria-live", "polite");
      form.appendChild(status);

      form.addEventListener("submit", function (event) {
        event.preventDefault();
        button.disabled = true;
        status.textContent = "Sendingâ€¦";
        var data = {};
        Object.keys(inputs).forEach(function (key) { data[key] = inputs[key].value; });
        fetch(config.submission_url, {
          method: "POST",
          mode: "cors",
          credentials: "omit",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ data: data, website: honey.value })
        }).then(function (response) {
          if (response.status === 429) throw new Error("Too many attempts. Please try again shortly.");
          if (!response.ok && response.status !== 202) return response.json().then(function (body) { throw new Error(typeof body.detail === "string" ? body.detail : "Please check your details and try again."); });
          status.textContent = "Thank you. Your submission was received.";
          form.reset();
        }).catch(function (error) {
          status.textContent = error.message || "Unable to submit right now. Please try again.";
        }).finally(function () {
          button.disabled = false;
        });
      });
      card.appendChild(form);
      root.appendChild(card);
    })
    .catch(function (error) { showError(error.message || "Unable to load this widget."); });
})();