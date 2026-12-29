(() => {
  const form = document.getElementById("deriveForm");
  const tabGenerate = document.getElementById("tabGenerate");
  const tabRotate = document.getElementById("tabRotate");
  const siteInput = document.getElementById("site");
  const loginInput = document.getElementById("login");
  const passphraseInput = document.getElementById("passphrase");
  const togglePassphraseBtn = document.getElementById("togglePassphrase");
  const lengthInput = document.getElementById("length");
  const lengthValue = document.getElementById("lengthValue");
  const epochInput = document.getElementById("epoch");
  const submitBtn = document.getElementById("submitBtn");
  const submitLabel = document.getElementById("submitLabel");
  const clearBtn = document.getElementById("clearBtn");
  const errorBanner = document.getElementById("errorBanner");
  const resultSection = document.getElementById("resultSection");
  const passwordRows = document.getElementById("passwordRows");
  const fingerprintValue = document.getElementById("fingerprintValue");
  const pepperHintValue = document.getElementById("pepperHintValue");
  const healthStatus = document.getElementById("healthStatus");
  const healthText = document.getElementById("healthText");

  let mode = "generate";

  function getCurrentUtcQuarter() {
    const now = new Date();
    const quarter = Math.floor(now.getUTCMonth() / 3) + 1;
    return `${now.getUTCFullYear()}-Q${quarter}`;
  }

  function setMode(nextMode) {
    mode = nextMode;
    const isGenerate = mode === "generate";

    tabGenerate.classList.toggle("is-active", isGenerate);
    tabGenerate.setAttribute("aria-selected", String(isGenerate));
    tabRotate.classList.toggle("is-active", !isGenerate);
    tabRotate.setAttribute("aria-selected", String(!isGenerate));

    submitLabel.textContent = isGenerate
      ? "Generate password"
      : "Generate rotation pair";

    hideError();
    clearResults();
  }

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.hidden = false;
  }

  function hideError() {
    errorBanner.textContent = "";
    errorBanner.hidden = true;
  }

  function clearResults() {
    passwordRows.replaceChildren();
    fingerprintValue.textContent = "";
    pepperHintValue.textContent = "";
    resultSection.hidden = true;
  }

  function createPasswordRow({ title, epoch, password }) {
    const row = document.createElement("div");
    row.className = "password-row";

    const header = document.createElement("div");
    header.className = "password-row-header";

    const titleEl = document.createElement("span");
    titleEl.className = "password-row-title";
    titleEl.textContent = title;

    const epochTag = document.createElement("span");
    epochTag.className = "epoch-tag";
    epochTag.textContent = epoch;

    header.append(titleEl, epochTag);

    const box = document.createElement("div");
    box.className = "password-box";

    const valueEl = document.createElement("code");
    valueEl.className = "password-value is-masked";
    const maskedText = "\u2022".repeat(password.length);
    valueEl.textContent = maskedText;

    let revealed = false;

    const revealBtn = document.createElement("button");
    revealBtn.type = "button";
    revealBtn.className = "row-btn";
    revealBtn.textContent = "Show";
    revealBtn.setAttribute("aria-pressed", "false");
    revealBtn.addEventListener("click", () => {
      revealed = !revealed;
      valueEl.textContent = revealed ? password : maskedText;
      valueEl.classList.toggle("is-masked", !revealed);
      revealBtn.textContent = revealed ? "Hide" : "Show";
      revealBtn.setAttribute("aria-pressed", String(revealed));
    });

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "row-btn";
    copyBtn.textContent = "Copy";
    let copyTimer = null;

    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(password);
        copyBtn.textContent = "Copied";
        copyBtn.classList.add("is-copied");
        if (copyTimer) {
          clearTimeout(copyTimer);
        }
        copyTimer = setTimeout(() => {
          copyBtn.textContent = "Copy";
          copyBtn.classList.remove("is-copied");
        }, 1600);
      } catch {
        showError("Clipboard access was blocked by the browser. Click Show to copy manually.");
      }
    });

    box.append(valueEl, revealBtn, copyBtn);
    row.append(header, box);
    return row;
  }

  function extractErrorMessage(data, fallback) {
    if (!data || !data.detail) {
      return fallback;
    }
    if (typeof data.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      const first = data.detail[0];
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : "";
      return field ? `${field}: ${first.msg}` : first.msg;
    }
    return fallback;
  }

  async function checkHealth() {
    try {
      const resp = await fetch("/health", { cache: "no-store" });
      if (!resp.ok) {
        throw new Error("Unhealthy");
      }
      const data = await resp.json();
      if (data.status === "ok") {
        healthStatus.dataset.state = "online";
        healthText.textContent = "API Online";
        return;
      }
      throw new Error("Unexpected status");
    } catch {
      healthStatus.dataset.state = "offline";
      healthText.textContent = "API Offline";
    }
  }

  tabGenerate.addEventListener("click", () => setMode("generate"));
  tabRotate.addEventListener("click", () => setMode("rotate"));

  lengthInput.addEventListener("input", () => {
    lengthValue.textContent = lengthInput.value;
  });

  function setPassphraseVisibility(visible) {
    passphraseInput.type = visible ? "text" : "password";
    togglePassphraseBtn.setAttribute("aria-pressed", String(visible));
    togglePassphraseBtn.setAttribute(
      "aria-label",
      visible ? "Hide passphrase" : "Show passphrase"
    );
    const eyeIcon = togglePassphraseBtn.querySelector(".icon-eye");
    const eyeOffIcon = togglePassphraseBtn.querySelector(".icon-eye-off");
    if (visible) {
      eyeIcon.setAttribute("hidden", "");
      eyeOffIcon.removeAttribute("hidden");
    } else {
      eyeIcon.removeAttribute("hidden");
      eyeOffIcon.setAttribute("hidden", "");
    }
  }

  togglePassphraseBtn.addEventListener("click", () => {
    setPassphraseVisibility(passphraseInput.type === "password");
  });

  clearBtn.addEventListener("click", () => {
    form.reset();
    lengthInput.value = "16";
    lengthValue.textContent = "16";
    setPassphraseVisibility(false);
    hideError();
    clearResults();
    siteInput.focus();
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    hideError();

    const site = siteInput.value.trim();
    const login = loginInput.value.trim();
    const passphrase = passphraseInput.value;
    const length = Number.parseInt(lengthInput.value, 10);
    const epoch = epochInput.value.trim();

    if (!site || !login || !passphrase) {
      showError("Fill in site, login, and master passphrase to derive a password.");
      return;
    }

    const payload = { site, login, passphrase, length };
    if (epoch) {
      payload.epoch = epoch;
    }

    submitBtn.disabled = true;
    submitLabel.textContent = "Deriving...";

    try {
      const endpoint = mode === "generate" ? "/generate" : "/rotate";
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        cache: "no-store",
        body: JSON.stringify(payload),
      });

      const data = await resp.json().catch(() => null);
      if (!resp.ok) {
        showError(extractErrorMessage(data, `Request failed (${resp.status}).`));
        clearResults();
        return;
      }

      passwordRows.replaceChildren();
      if (mode === "generate") {
        passwordRows.append(
          createPasswordRow({
            title: "Derived password",
            epoch: data.epoch,
            password: data.password,
          })
        );
      } else {
        passwordRows.append(
          createPasswordRow({
            title: "Previous password",
            epoch: data.previous_epoch,
            password: data.previous_password,
          }),
          createPasswordRow({
            title: "Current password",
            epoch: data.current_epoch,
            password: data.current_password,
          })
        );
      }

      fingerprintValue.textContent = data.fingerprint;
      pepperHintValue.textContent = data.pepper_hint;
      resultSection.hidden = false;
    } catch {
      showError("Could not reach the ChronoPass API. Make sure the server is running.");
      clearResults();
    } finally {
      submitBtn.disabled = false;
      submitLabel.textContent =
        mode === "generate" ? "Generate password" : "Generate rotation pair";
    }
  });

  epochInput.placeholder = getCurrentUtcQuarter();
  checkHealth();
})();
