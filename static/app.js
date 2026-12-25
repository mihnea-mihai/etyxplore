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

function pickLang(btn) {
  document.getElementById("lang-code").value = btn.dataset.code;
  const box = document.getElementById("lang-selected");
  box.innerHTML = "";
  box.appendChild(makeChip(btn.dataset.code,
    btn.dataset.name + " (" + btn.dataset.code + ")", clearLang, "text-bg-primary"));
  document.getElementById("lang-filter").value = "";
  clearDropdown("lang-dropdown");
}

function clearLang() {
  document.getElementById("lang-code").value = "";
  document.getElementById("lang-selected").innerHTML = "";
}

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
