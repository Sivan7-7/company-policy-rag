const chat = document.querySelector("#chat");
const form = document.querySelector("#askForm");
const questionInput = document.querySelector("#question");
const askBtn = document.querySelector("#askBtn");
const syncBtn = document.querySelector("#syncBtn");
const statusEl = document.querySelector("#status");
const fileInput = document.querySelector("#fileInput");

function addMessage(role, html) {
  const el = document.createElement("article");
  el.className = `message ${role}`;
  el.innerHTML = html;
  chat.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
  return el;
}

function escapeHtml(value) {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function loadStatus() {
  const res = await fetch("/api/status");
  const data = await res.json();
  statusEl.textContent = `已索引 ${data.indexed_files} 个文件，${data.vector_count} 个向量片段`;
}

async function syncIndex() {
  syncBtn.disabled = true;
  syncBtn.textContent = "同步中...";
  try {
    const res = await fetch("/api/reindex", { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "同步失败");
    addMessage("system", `索引已同步：更新 ${data.added_or_updated_files} 个文件，删除 ${data.removed_files} 个文件。`);
    await loadStatus();
  } catch (err) {
    addMessage("system", escapeHtml(err.message));
  } finally {
    syncBtn.disabled = false;
    syncBtn.textContent = "同步索引";
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;

  addMessage("user", escapeHtml(question));
  questionInput.value = "";
  askBtn.disabled = true;
  const thinking = addMessage("assistant", "正在检索政策文件并生成回答...");

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "请求失败");

    const sources = data.sources
      .map((item) => {
        const page = item.page === null || item.page === undefined ? "" : ` · 第 ${Number(item.page) + 1} 页`;
        const chunk = item.chunk === null || item.chunk === undefined ? "" : ` · 片段 ${item.chunk}`;
        return `<div class="source"><strong>${escapeHtml(item.source)}${page}${chunk}</strong>${escapeHtml(item.preview)}</div>`;
      })
      .join("");

    thinking.innerHTML = `${escapeHtml(data.answer).replaceAll("\n", "<br>")}<div class="sources">${sources}</div>`;
  } catch (err) {
    thinking.textContent = err.message;
  } finally {
    askBtn.disabled = false;
    questionInput.focus();
  }
});

syncBtn.addEventListener("click", syncIndex);

fileInput.addEventListener("change", async () => {
  const file = fileInput.files[0];
  if (!file) return;
  const body = new FormData();
  body.append("file", file);

  addMessage("system", `正在上传并索引：${escapeHtml(file.name)}`);
  try {
    const res = await fetch("/api/upload", { method: "POST", body });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "上传失败");
    addMessage("system", `上传完成：更新 ${data.added_or_updated_files} 个文件，新增 ${data.chunks_indexed} 个向量片段。`);
    await loadStatus();
  } catch (err) {
    addMessage("system", escapeHtml(err.message));
  } finally {
    fileInput.value = "";
  }
});

addMessage("system", "请上传或放入政策文件，然后直接提问。");
loadStatus().catch(() => {
  statusEl.textContent = "索引状态读取失败";
});

