const state = {
  appData: null,
  activeView: "ask",
  noteStyle: "short",
  lastNotesMd: "",
  flashcards: [],
  cardIndex: 0,
  quizQuestions: [],
  vaultTab: "chats",
  timerSeconds: 25 * 60,
  timerBaseMinutes: 25,
  timerInterval: null,
};

function toast(msg) {
  const box = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  box.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderMarkdown(md) {
  let html = escapeHtml(md || "");
  html = html.replace(/^### (.*)$/gm, "<h4>$1</h4>");
  html = html.replace(/^## (.*)$/gm, "<h3>$1</h3>");
  html = html.replace(/^# (.*)$/gm, "<h2>$1</h2>");
  html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/^- (.*)$/gm, "<li>$1</li>");
  html = html.replace(/(<li>.*<\/li>)/gs, "<ul>$1</ul>");
  html = html.replace(/\n\n/g, "<br><br>");
  html = html.replace(/\n/g, "<br>");
  return html;
}

async function api(url, options = {}) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function switchView(view) {
  state.activeView = view;
  document.querySelectorAll(".view").forEach((el) => el.classList.remove("active"));
  const target = document.getElementById(`view-${view}`);
  if (target) target.classList.add("active");

  document.querySelectorAll("[data-view]").forEach((btn) => {
    if (btn.classList.contains("nav-item") || btn.classList.contains("bnav-item")) {
      btn.classList.toggle("active", btn.dataset.view === view);
    }
  });
}

document.querySelectorAll("[data-view]").forEach((el) => {
  el.addEventListener("click", () => switchView(el.dataset.view));
});

async function refreshState() {
  try {
    const data = await api("/api/state");
    state.appData = data;
    applyStateToUI(data);
  } catch (err) {
    toast(err.message);
  }
}

function applyStateToUI(data) {
  const { user, document: doc, has_gemini_key, stats, suggested_questions } = data;
  const initials = (user.name || "S")
    .split(" ")
    .map((p) => p[0]?.toUpperCase() || "")
    .slice(0, 2)
    .join("");

  ["sidebar-avatar", "topbar-avatar", "profile-avatar"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.innerHTML = user.avatar_url
      ? `<img src="${escapeHtml(user.avatar_url)}" alt="avatar" />`
      : escapeHtml(initials);
  });

  document.getElementById("sidebar-user-name").textContent = user.name;
  document.getElementById("sidebar-user-email").textContent = user.email;
  document.getElementById("profile-name").textContent = user.name;
  document.getElementById("profile-email").textContent = user.email;
  document.getElementById("profile-provider").textContent = `${user.provider.toUpperCase()} ACCOUNT`;

  const oauthBox = document.getElementById("google-oauth-box");
  if (data.google_oauth_configured && data.google_auth_url) {
    oauthBox.classList.remove("hidden");
    document.getElementById("btn-google-signin").href = data.google_auth_url;
  } else {
    oauthBox.classList.add("hidden");
  }

  document.getElementById("mode-text").textContent = has_gemini_key ? "Gemini AI Mode" : "Free Offline Mode";
  document.getElementById("mode-dot").classList.toggle("ai", has_gemini_key);

  document.getElementById("doc-badge").textContent = doc ? doc.filename : "No PDF loaded";
  document.getElementById("upload-label").textContent = doc ? "Switch Study PDF" : "Upload Study PDF";

  document.getElementById("kpi-pages").textContent = doc ? doc.total_pages : 0;
  document.getElementById("kpi-accuracy").textContent = `${stats.overall_accuracy}%`;
  document.getElementById("kpi-cards").textContent = `${stats.flashcards_mastered}/${stats.flashcards_reviewed}`;
  document.getElementById("kpi-focus").textContent = `${stats.focus_minutes}m`;

  const hasDoc = Boolean(doc);
  document.getElementById("ask-empty-state").classList.toggle("hidden", hasDoc);
  document.getElementById("chat-workspace").classList.toggle("hidden", !hasDoc);

  const sugBar = document.getElementById("suggested-bar");
  sugBar.innerHTML = "";
  (suggested_questions || []).forEach((q) => {
    const btn = document.createElement("button");
    btn.className = "sug-chip";
    btn.textContent = q;
    btn.onclick = () => sendChatQuestion(q);
    sugBar.appendChild(btn);
  });

  renderStatsTab(stats);
  renderVault();
}

// --- PDF Upload & Sample ---
document.getElementById("pdf-file-input").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  toast("Indexing PDF...");
  try {
    await api("/api/upload", { method: "POST", body: formData });
    document.getElementById("chat-messages").innerHTML = "";
    toast(`Loaded ${file.name}`);
    await refreshState();
  } catch (err) {
    toast(err.message);
  }
});

async function loadSampleNotes() {
  toast("Loading Sample ML Notes...");
  try {
    await api("/api/load-sample", { method: "POST" });
    document.getElementById("chat-messages").innerHTML = "";
    toast("Sample ML Notes ready!");
    await refreshState();
  } catch (err) {
    toast(err.message);
  }
}

document.getElementById("btn-load-sample").addEventListener("click", loadSampleNotes);
document.getElementById("btn-empty-sample").addEventListener("click", loadSampleNotes);

// --- Chat ---
async function sendChatQuestion(text) {
  const q = text.trim();
  if (!q) return;
  const box = document.getElementById("chat-messages");
  const userMsg = document.createElement("div");
  userMsg.className = "msg user";
  userMsg.textContent = q;
  box.appendChild(userMsg);

  const aiMsg = document.createElement("div");
  aiMsg.className = "msg ai";
  aiMsg.textContent = "Thinking...";
  box.appendChild(aiMsg);
  box.scrollTop = box.scrollHeight;

  try {
    const res = await api("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q }),
    });
    let sourcesHtml = "";
    if (res.sources?.length) {
      sourcesHtml = `<div class="sources-box"><strong>Sources:</strong> ${res.sources
        .map((s) => `Page ${s.page} (${Math.round(s.score * 100)}%)`)
        .join(" · ")}</div>`;
    }
    aiMsg.innerHTML = renderMarkdown(res.answer) + sourcesHtml;
    box.scrollTop = box.scrollHeight;
    await refreshState();
  } catch (err) {
    aiMsg.textContent = `Error: ${err.message}`;
  }
}

document.getElementById("chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const val = input.value;
  input.value = "";
  sendChatQuestion(val);
});

// --- Notes & Explainer ---
document.querySelectorAll("#note-style-group .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#note-style-group .seg-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.noteStyle = btn.dataset.style;
  });
});

document.getElementById("btn-gen-notes").addEventListener("click", async () => {
  const out = document.getElementById("notes-output");
  out.innerHTML = "<p class='muted'>Generating notes...</p>";
  try {
    const res = await api("/api/notes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ style: state.noteStyle }),
    });
    state.lastNotesMd = res.notes;
    out.innerHTML = renderMarkdown(res.notes);
    document.getElementById("btn-dl-notes").classList.remove("hidden");
    toast("Notes generated & saved to Vault!");
    await refreshState();
  } catch (err) {
    out.innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
});

document.getElementById("btn-dl-notes").addEventListener("click", () => {
  const blob = new Blob([state.lastNotesMd], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "StudyLens_Notes.md";
  a.click();
});

document.getElementById("explain-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const topic = document.getElementById("explain-input").value.trim();
  const out = document.getElementById("explain-output");
  if (!topic) return toast("Enter a topic name");
  out.innerHTML = "<p class='muted'>Explaining...</p>";
  try {
    const res = await api("/api/explain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic }),
    });
    out.innerHTML = renderMarkdown(res.explanation);
  } catch (err) {
    out.innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
});

// --- 3D Flashcards ---
function renderFlashcard() {
  const cards = state.flashcards;
  if (!cards.length) return;
  const idx = ((state.cardIndex % cards.length) + cards.length) % cards.length;
  state.cardIndex = idx;
  const card = cards[idx];
  document.getElementById("flip-card").classList.remove("flipped");
  document.getElementById("card-front-pill").textContent = `CARD ${idx + 1}/${cards.length} · ${card.topic}`;
  document.getElementById("card-back-pill").textContent = `ANSWER · ${card.topic}`;
  document.getElementById("card-front-text").textContent = card.front;
  document.getElementById("card-back-text").textContent = card.back;
  document.getElementById("card-progress-fill").style.width = `${((idx + 1) / cards.length) * 100}%`;
}

document.getElementById("btn-gen-cards").addEventListener("click", async () => {
  const num_cards = Number(document.getElementById("cards-count").value);
  toast("Building flashcard deck...");
  try {
    const res = await api("/api/flashcards", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ num_cards }),
    });
    state.flashcards = res.cards;
    state.cardIndex = 0;
    document.getElementById("flashcard-stage").classList.remove("hidden");
    document.getElementById("cards-empty-msg").classList.add("hidden");
    renderFlashcard();
  } catch (err) {
    toast(err.message);
  }
});

const toggleFlip = () => document.getElementById("flip-card").classList.toggle("flipped");
document.getElementById("flip-scene").addEventListener("click", toggleFlip);
document.getElementById("btn-card-flip").addEventListener("click", toggleFlip);
document.getElementById("btn-card-prev").addEventListener("click", () => {
  state.cardIndex -= 1;
  renderFlashcard();
});

async function markCard(mastered) {
  try {
    await api("/api/flashcards/mark", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mastered }),
    });
    state.cardIndex += 1;
    renderFlashcard();
    toast(mastered ? "Marked as mastered!" : "Saved for review");
    await refreshState();
  } catch (err) {
    toast(err.message);
  }
}

document.getElementById("btn-card-gotit").addEventListener("click", () => markCard(true));
document.getElementById("btn-card-again").addEventListener("click", () => markCard(false));

// --- Quiz ---
document.getElementById("btn-gen-quiz").addEventListener("click", async () => {
  const num_questions = Number(document.getElementById("quiz-count").value);
  const focus_topic = document.getElementById("quiz-focus").value.trim();
  const container = document.getElementById("quiz-container");
  container.innerHTML = "<p class='muted'>Generating questions...</p>";
  try {
    const res = await api("/api/quiz", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ num_questions, focus_topic }),
    });
    state.quizQuestions = res.questions;
    renderQuiz();
  } catch (err) {
    container.innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
});

function renderQuiz() {
  const container = document.getElementById("quiz-container");
  const qs = state.quizQuestions;
  container.innerHTML = qs
    .map(
      (q, i) => `
    <div class="quiz-q-card" id="q-card-${i}">
      <strong>Q${i + 1}. (${escapeHtml(q.topic)})</strong> ${escapeHtml(q.question)}
      ${q.options
        .map(
          (opt, oi) => `
        <label class="quiz-opt" id="q-${i}-opt-${oi}">
          <input type="radio" name="q_${i}" value="${oi}" />
          <span>${escapeHtml(opt)}</span>
        </label>
      `
        )
        .join("")}
      <div class="muted hidden" id="q-exp-${i}" style="margin-top:8px;"></div>
    </div>
  `
    )
    .join("");

  const submitBtn = document.createElement("button");
  submitBtn.className = "btn-primary";
  submitBtn.textContent = "Submit Quiz";
  submitBtn.onclick = submitQuiz;
  container.appendChild(submitBtn);
}

async function submitQuiz() {
  const qs = state.quizQuestions;
  const results = [];
  let score = 0;

  for (let i = 0; i < qs.length; i++) {
    const chosen = document.querySelector(`input[name="q_${i}"]:checked`);
    if (!chosen) return toast(`Please answer Question ${i + 1}`);
    const val = Number(chosen.value);
    const isCorrect = val === qs[i].correct_index;
    if (isCorrect) score++;
    results.push({ topic: qs[i].topic, is_correct: isCorrect });

    document.getElementById(`q-${i}-opt-${qs[i].correct_index}`).classList.add("correct");
    if (!isCorrect) document.getElementById(`q-${i}-opt-${val}`).classList.add("wrong");
    const exp = document.getElementById(`q-exp-${i}`);
    exp.textContent = qs[i].explanation;
    exp.classList.remove("hidden");
  }

  await api("/api/quiz/submit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ results }),
  });
  toast(`Quiz Score: ${score} / ${qs.length}`);
  await refreshState();
}

// --- Pomodoro Timer & Stats ---
function updateTimerDisplay() {
  const m = String(Math.floor(state.timerSeconds / 60)).padStart(2, "0");
  const s = String(state.timerSeconds % 60).padStart(2, "0");
  document.getElementById("timer-display").textContent = `${m}:${s}`;
}

document.querySelectorAll("[data-mins]").forEach((btn) => {
  btn.addEventListener("click", () => {
    clearInterval(state.timerInterval);
    state.timerInterval = null;
    document.getElementById("btn-timer-start").textContent = "Start";
    document.querySelectorAll("[data-mins]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.timerBaseMinutes = Number(btn.dataset.mins);
    state.timerSeconds = state.timerBaseMinutes * 60;
    updateTimerDisplay();
  });
});

document.getElementById("btn-timer-start").addEventListener("click", (e) => {
  if (state.timerInterval) {
    clearInterval(state.timerInterval);
    state.timerInterval = null;
    e.target.textContent = "Resume";
  } else {
    e.target.textContent = "Pause";
    state.timerInterval = setInterval(async () => {
      if (state.timerSeconds > 0) {
        state.timerSeconds--;
        updateTimerDisplay();
      } else {
        clearInterval(state.timerInterval);
        state.timerInterval = null;
        e.target.textContent = "Start";
        await api("/api/focus", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ minutes: state.timerBaseMinutes }),
        });
        toast(`Session complete! Logged ${state.timerBaseMinutes}m.`);
        await refreshState();
      }
    }, 1000);
  }
});

document.getElementById("btn-timer-reset").addEventListener("click", () => {
  clearInterval(state.timerInterval);
  state.timerInterval = null;
  document.getElementById("btn-timer-start").textContent = "Start";
  state.timerSeconds = state.timerBaseMinutes * 60;
  updateTimerDisplay();
});

document.getElementById("btn-timer-log").addEventListener("click", async () => {
  await api("/api/focus", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ minutes: state.timerBaseMinutes }),
  });
  toast(`Logged ${state.timerBaseMinutes} focus minutes!`);
  await refreshState();
});

function renderStatsTab(stats) {
  const weakBanner = document.getElementById("weak-topics-banner");
  if (stats.weak_topics?.length) {
    weakBanner.textContent = `Recommended to revise (<70%): ${stats.weak_topics.join(", ")}`;
    weakBanner.classList.remove("hidden");
  } else {
    weakBanner.classList.add("hidden");
  }

  const bars = document.getElementById("topic-bars");
  if (!stats.topics?.length) {
    bars.innerHTML = "<p class='muted'>Complete a quiz to view topic accuracy.</p>";
    return;
  }
  bars.innerHTML = stats.topics
    .map(
      (t) => `
    <div class="topic-bar-row">
      <div class="topic-bar-head"><span>${escapeHtml(t.Topic)}</span><span>${t["Accuracy (%)"]}%</span></div>
      <div class="progress-track"><div class="progress-fill" style="width:${t["Accuracy (%)"]}%"></div></div>
    </div>
  `
    )
    .join("");
}

document.getElementById("btn-reset-progress").addEventListener("click", async () => {
  await api("/api/progress/reset", { method: "POST" });
  toast("Progress reset");
  await refreshState();
});

// --- Vault ---
document.querySelectorAll("#vault-tabs .seg-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#vault-tabs .seg-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.vaultTab = btn.dataset.vault;
    renderVault();
  });
});

function renderVault() {
  if (!state.appData) return;
  const container = document.getElementById("vault-content");
  const { history, pages } = state.appData;

  if (state.vaultTab === "chats") {
    if (!history.chats.length) {
      container.innerHTML = "<p class='muted'>No Q&A history yet.</p>";
      return;
    }
    container.innerHTML = history.chats
      .map(
        (c) => `
      <div class="vault-item">
        <div class="muted">${escapeHtml(c.timestamp)} · ${escapeHtml(c.document)} · ${escapeHtml(c.mode.toUpperCase())}</div>
        <strong>Q: ${escapeHtml(c.question)}</strong>
        <div class="markdown-output" style="margin-top:6px;">${renderMarkdown(c.answer)}</div>
      </div>
    `
      )
      .join("");
  } else if (state.vaultTab === "notes") {
    if (!history.notes.length) {
      container.innerHTML = "<p class='muted'>No saved notes yet.</p>";
      return;
    }
    container.innerHTML = history.notes
      .map(
        (n) => `
      <div class="vault-item">
        <div class="muted">${escapeHtml(n.timestamp)} · ${escapeHtml(n.document)} · ${escapeHtml(n.style)}</div>
        <div class="markdown-output" style="margin-top:6px;">${renderMarkdown(n.content)}</div>
      </div>
    `
      )
      .join("");
  } else {
    if (!pages.length) {
      container.innerHTML = "<p class='muted'>Upload a PDF to inspect extracted pages.</p>";
      return;
    }
    container.innerHTML = pages
      .map(
        (p) => `
      <div class="vault-item">
        <strong>Page ${p.page} (${p.chars} chars)</strong>
        <p class="muted" style="white-space:pre-wrap;margin-top:6px;">${escapeHtml(p.text)}</p>
      </div>
    `
      )
      .join("");
  }
}

// --- Profile & API Key ---
document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = document.getElementById("login-name").value;
  const email = document.getElementById("login-email").value;
  await api("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email }),
  });
  toast("Profile updated!");
  await refreshState();
});

document.getElementById("btn-logout").addEventListener("click", async () => {
  await api("/api/auth/logout", { method: "POST" });
  toast("Signed out to Guest");
  await refreshState();
});

document.getElementById("apikey-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const api_key = document.getElementById("apikey-input").value;
  await api("/api/settings/apikey", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ api_key }),
  });
  toast(api_key.trim() ? "Gemini API key saved!" : "Switched to Offline Mode");
  await refreshState();
});

refreshState();
