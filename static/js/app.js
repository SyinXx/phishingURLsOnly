const form = document.getElementById("scan-form");
const urlInput = document.getElementById("url-input");
const scanBtn = document.getElementById("scan-btn");
const errorMsg = document.getElementById("error-msg");
const resultCard = document.getElementById("result-card");

const riskBadge = document.getElementById("risk-badge");
const scoreValue = document.getElementById("score-value");
const meterFill = document.getElementById("meter-fill");
const resultUrl = document.getElementById("result-url");
const resultCategory = document.getElementById("result-category");
const resultDanger = document.getElementById("result-danger");
const resultNote = document.getElementById("result-note");

let scoreFrameId = null;

function normalizeUrl(raw) {
  const trimmed = raw.trim();
  if (!trimmed) return "";
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

function animateScore(target, duration = 650) {
  if (scoreFrameId) cancelAnimationFrame(scoreFrameId);
  const clamped = Math.min(Math.max(Number(target) || 0, 0), 100);
  const start = performance.now();

  const tick = (now) => {
    const progress = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = (clamped * eased).toFixed(1);
    scoreValue.textContent = `${current}%`;

    if (progress < 1) {
      scoreFrameId = requestAnimationFrame(tick);
    } else {
      scoreValue.textContent = `${clamped.toFixed(1)}%`;
    }
  };

  scoreFrameId = requestAnimationFrame(tick);
}

function showError(message) {
  errorMsg.textContent = message;
  errorMsg.classList.remove("hidden");
  resultCard.classList.add("hidden");
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const url = normalizeUrl(urlInput.value);
  if (!url) {
    showError("Enter a URL to scan.");
    return;
  }

  urlInput.value = url;
  errorMsg.classList.add("hidden");
  resultCard.classList.add("hidden");
  meterFill.style.width = "0%";

  scanBtn.disabled = true;
  scanBtn.textContent = "Scanning...";

  try {
    const res = await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    const contentType = res.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
      ? await res.json()
      : { error: await res.text() };

    if (!res.ok) {
      throw new Error(data.error || `Scan failed (${res.status}).`);
    }

    const level = ["low", "medium", "high"].includes(data.risk_level)
      ? data.risk_level
      : "low";
    const score = Math.min(Math.max(Number(data.phishing_score) || 0, 0), 100);

    riskBadge.textContent = level.toUpperCase();
    riskBadge.className = `badge ${level}`;

    meterFill.className = `meter-fill ${level}`;
    resultUrl.textContent = data.url || url;
    resultCategory.textContent = data.category || "unknown";
    resultDanger.textContent = data.is_danger ? "Flagged as risky" : "No high-risk flag";
    resultNote.textContent = data.note || "—";

    resultCard.classList.remove("hidden");

    // Trigger CSS width transition on the next paint after un-hiding.
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        meterFill.style.width = `${score}%`;
      });
    });

    animateScore(score);
  } catch (err) {
    showError(err.message || "Unexpected error while scanning URL.");
  } finally {
    scanBtn.disabled = false;
    scanBtn.textContent = "Scan URL";
  }
});