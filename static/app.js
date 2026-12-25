// etyxplore UI helpers: lookup dropdowns + languages-of-interest cookie.

function clearDropdown(id) {
  const el = document.getElementById(id);
  if (el) el.innerHTML = "";
}

function makeChip(code, label, removeFn, colorClass) {
  const chip = document.createElement("span");
  chip.className = "badge " + colorClass + " d-inline-flex align-items-center";
  chip.dataset.code = code;
  chip.textContent = label + " ";
  const x = document.createElement("button");
  x.type = "button";
  x.className = "btn-close btn-close-white ms-1";
  x.style.fontSize = ".55rem";
  x.setAttribute("aria-label", "Remove");
  x.onclick = removeFn;
  chip.appendChild(x);
  return chip;
}

// --- word dropdown ---

function pickWord(btn) {
  const input = document.getElementById("word-input");
  input.value = btn.dataset.word;
  clearDropdown("word-dropdown");
  input.focus();
}

// --- single language picker ---
// Combobox like the word picker: the pick shows in the input itself as
// "Name (code)"; the hidden #lang-code (inside the search form) carries the
// submission value. No chip — chips are only for the multi-select below.

function pickLang(btn) {
  const input = document.getElementById("lang-filter");
  document.getElementById("lang-code").value = btn.dataset.code;
  input.value = btn.dataset.name + " (" + btn.dataset.code + ")";
  clearDropdown("lang-dropdown");
}

// Delegated listeners, so script load order does not matter:
// - typing in the language box invalidates the pick: the hidden field is
//   cleared until an option is picked again (programmatic value sets, like
//   pickLang's, do not fire input events);
// - focusing the box with an active pick selects the whole label, so typing
//   replaces it instead of appending to it.
document.addEventListener("input", (e) => {
  if (e.target.id === "lang-filter") {
    document.getElementById("lang-code").value = "";
  }
});
document.addEventListener("focus", (e) => {
  if (e.target.id === "lang-filter" && document.getElementById("lang-code").value) {
    e.target.select();
  }
}, true);

// Clicking into the language box always queries with 0 characters, so the top
// languages by entry count show up even when the box holds a pick — the box's
// own value must not be sent as the filter on click. (The focus trigger was
// removed from hx-trigger in index.html to avoid a second, racing query.)
document.addEventListener("click", (e) => {
  if (e.target.id === "lang-filter") {
    htmx.ajax("GET", e.target.getAttribute("hx-get") + "?q=&mode=single",
      "#lang-dropdown");
  }
});

// --- languages of interest (cookie-persisted) ---

const LOI_COOKIE = "loi";

function loiCodes() {
  const raw = document.cookie.split("; ").find(c => c.startsWith(LOI_COOKIE + "="));
  return raw ? raw.substring(LOI_COOKIE.length + 1).split(",").filter(Boolean) : [];
}

function saveLoi(codes) {
  document.cookie = LOI_COOKIE + "=" + codes.join(",") + ";path=/;max-age=31536000;SameSite=Lax";
}

function addLoi(btn) {
  const code = btn.dataset.code;
  const codes = loiCodes();
  if (!codes.includes(code)) {
    codes.push(code);
    saveLoi(codes);
    document.getElementById("loi-chips").appendChild(
      makeChip(code, btn.dataset.name + " (" + code + ")",
        () => removeLoi(code), "text-bg-secondary"));
  }
  document.getElementById("loi-filter").value = "";
  clearDropdown("loi-dropdown");
}

function removeLoi(code) {
  saveLoi(loiCodes().filter(c => c !== code));
  const chip = document.querySelector("#loi-chips [data-code='" + CSS.escape(code) + "']");
  if (chip) chip.remove();
}

// --- close dropdowns when clicking outside a .lookup block ---

document.addEventListener("click", (e) => {
  if (!e.target.closest(".lookup")) {
    clearDropdown("word-dropdown");
    clearDropdown("lang-dropdown");
    clearDropdown("loi-dropdown");
  }
});
