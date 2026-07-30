let currentConversationId = null;

const chatWindow = document.getElementById("chatWindow");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const conversationList = document.getElementById("conversationList");
const newChatBtn = document.getElementById("newChatBtn");
const searchInput = document.getElementById("searchInput");
const searchResults = document.getElementById("searchResults");

function addMessageToWindow(role, content) {
  const div = document.createElement("div");
  div.className = `message ${role}`;
  div.textContent = content;
  chatWindow.appendChild(div);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function loadConversations() {
  const res = await fetch("/api/conversations");
  const data = await res.json();
  conversationList.innerHTML = "";
  data.forEach((conv) => {
    const div = document.createElement("div");
    div.className = "conversation-item" + (conv.id === currentConversationId ? " active" : "");
    div.textContent = conv.title;
    div.onclick = () => openConversation(conv.id);
    conversationList.appendChild(div);
  });
}

async function openConversation(id) {
  currentConversationId = id;
  chatWindow.innerHTML = "";
  const res = await fetch(`/api/conversations/${id}/messages`);
  const messages = await res.json();
  messages.forEach((m) => addMessageToWindow(m.role, m.content));
  loadConversations();
}

newChatBtn.onclick = () => {
  currentConversationId = null;
  chatWindow.innerHTML = "";
  loadConversations();
};

chatForm.onsubmit = async (e) => {
  e.preventDefault();
  const text = messageInput.value.trim();
  if (!text) return;

  addMessageToWindow("user", text);
  messageInput.value = "";

  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, conversation_id: currentConversationId }),
  });
  const data = await res.json();
  currentConversationId = data.conversation_id;
  addMessageToWindow("assistant", data.reply);
  loadConversations();
};

let searchTimeout;
searchInput.oninput = () => {
  clearTimeout(searchTimeout);
  const q = searchInput.value.trim();
  if (!q) {
    searchResults.innerHTML = "";
    return;
  }
  searchTimeout = setTimeout(async () => {
    const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
    const results = await res.json();
    searchResults.innerHTML = "";
    results.forEach((r) => {
      const div = document.createElement("div");
      div.className = "search-result-item";
      div.textContent = `[${r.conversation_title}] ${r.role}: ${r.content.slice(0, 60)}`;
      div.onclick = () => openConversation(r.conversation_id);
      searchResults.appendChild(div);
    });
  }, 300);
};

loadConversations();
