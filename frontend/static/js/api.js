
const API = "http://127.0.0.1:8000";

// --- Storage ||||||||||||||-
const getToken   = ()  => localStorage.getItem("lm_token");
const setToken   = (t) => localStorage.setItem("lm_token", t);
const getUser    = ()  => JSON.parse(localStorage.getItem("lm_user") || "null");
const setUser    = (u) => localStorage.setItem("lm_user", JSON.stringify(u));
const clearAuth  = ()  => {
  localStorage.removeItem("lm_token");
  localStorage.removeItem("lm_user");
};
const isLoggedIn = () => !!getToken();

const authHeaders = () => ({
  "Authorization": `Bearer ${getToken()}`
});

const jsonAuthHeaders = () => ({
  "Content-Type":  "application/json",
  "Authorization": `Bearer ${getToken()}`
});

// --- Auth ||||||||||||||----
async function apiRegister(data) {
  const r = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data)
  });
  return [r.status, await r.json()];
}

async function apiLogin(email, password) {
  const r = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password })
  });
  return [r.status, await r.json()];
}

async function apiMe() {
  const r = await fetch(`${API}/auth/me`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiUpdateProfile(display_name, bio) {
  const params = new URLSearchParams();
  if (display_name !== undefined) params.append("display_name", display_name);
  if (bio !== undefined) params.append("bio", bio);
  const r = await fetch(`${API}/auth/me?${params}`, {
    method: "PATCH", headers: authHeaders()
  });
  return [r.status, await r.json()];
}

async function apiUploadAvatar(file) {
  const fd = new FormData();
  fd.append("file", file);
  const r = await fetch(`${API}/users/me/avatar`, {
    method: "POST", headers: authHeaders(), body: fd
  });
  return [r.status, await r.json()];
}

// --- Posts ||||||||||||||---
async function apiUploadPost(file, caption, location) {
  const fd = new FormData();
  fd.append("file", file);
  if (caption)  fd.append("caption",  caption);
  if (location) fd.append("location", location);
  const r = await fetch(`${API}/posts/`, {
    method: "POST", headers: authHeaders(), body: fd
  });
  return [r.status, await r.json()];
}

async function apiGetPost(id) {
  const r = await fetch(`${API}/posts/${id}`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiDeletePost(id) {
  const r = await fetch(`${API}/posts/${id}`, {
    method: "DELETE", headers: authHeaders()
  });
  return r.status;
}

async function apiHomeFeed(skip = 0) {
  const r = await fetch(`${API}/posts/feed/home?skip=${skip}`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiExploreFeed(skip = 0) {
  const r = await fetch(`${API}/posts/feed/explore?skip=${skip}`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiSearchHashtag(tag) {
  const r = await fetch(`${API}/posts/search/hashtag?tag=${encodeURIComponent(tag)}`,
    { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiLikePost(id) {
  const r = await fetch(`${API}/posts/${id}/like`, {
    method: "POST", headers: authHeaders()
  });
  return [r.status, await r.json()];
}

async function apiSavePost(id) {
  const r = await fetch(`${API}/posts/${id}/save`, {
    method: "POST", headers: authHeaders()
  });
  return [r.status, await r.json()];
}

async function apiMySaved() {
  const r = await fetch(`${API}/posts/me/saved`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiTrending() {
  const r = await fetch(`${API}/posts/hashtags/trending`);
  return [r.status, await r.json()];
}

// --- Stories ||||||||||||||-
async function apiUploadStory(file, caption) {
  const fd = new FormData();
  fd.append("file", file);
  if (caption) fd.append("caption", caption);
  const r = await fetch(`${API}/stories/`, {
    method: "POST", headers: authHeaders(), body: fd
  });
  return [r.status, await r.json()];
}

async function apiStoryFeed() {
  const r = await fetch(`${API}/stories/feed`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiUserStories(username) {
  const r = await fetch(`${API}/stories/user/${username}`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

// --- Comments ||||||||||||||
async function apiGetComments(postId) {
  const r = await fetch(`${API}/posts/${postId}/comments`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiAddComment(postId, body) {
  const r = await fetch(`${API}/posts/${postId}/comments`, {
    method: "POST",
    headers: jsonAuthHeaders(),
    body: JSON.stringify({ body })
  });
  return [r.status, await r.json()];
}

async function apiDeleteComment(id) {
  const r = await fetch(`${API}/comments/${id}`, {
    method: "DELETE", headers: authHeaders()
  });
  return r.status;
}

// --- Profiles ||||||||||||||
async function apiGetProfile(username) {
  const r = await fetch(`${API}/users/${username}`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiGetUserPosts(username) {
  const r = await fetch(`${API}/users/${username}/posts`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiFollow(username) {
  const r = await fetch(`${API}/users/${username}/follow`, {
    method: "POST", headers: authHeaders()
  });
  return [r.status, await r.json()];
}

async function apiGetFollowers(username) {
  const r = await fetch(`${API}/users/${username}/followers`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiGetFollowing(username) {
  const r = await fetch(`${API}/users/${username}/following`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiSuggestions() {
  const r = await fetch(`${API}/users/suggestions/follow`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiGetMessages(username) {
  const r = await fetch(`${API}/users/${username}/messages`, { headers: authHeaders() });
  return [r.status, await r.json()];
}

async function apiSendMessage(username, body) {
  const r = await fetch(`${API}/users/${username}/messages`, {
    method: "POST",
    headers: jsonAuthHeaders(),
    body: JSON.stringify({ body })
  });
  return [r.status, await r.json()];
}

// --- UI Helpers ----====
function showToast(msg, type = "") {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.className   = `toast ${type} show`;
  setTimeout(() => el.className = `toast ${type}`, 2800);
}

function timeAgo(iso) {
  const s = (Date.now() - new Date(iso)) / 1000;
  if (s < 60)     return `${Math.floor(s)}s ago`;
  if (s < 3600)   return `${Math.floor(s / 60)}m ago`;
  if (s < 86400)  return `${Math.floor(s / 3600)}h ago`;
  if (s < 604800) return `${Math.floor(s / 86400)}d ago`;
  return new Date(iso).toLocaleDateString("en-ZA", { day: "numeric", month: "short" });
}

function initTheme() {
  const t   = localStorage.getItem("lm_theme") || "dark";
  document.documentElement.setAttribute("data-theme", t === "light" ? "light" : "");
  const btn = document.getElementById("themeBtn");
  if (btn) btn.textContent = t === "light" ? "🌙" : "☀️";
}

function toggleTheme() {
  const light = document.documentElement.getAttribute("data-theme") === "light";
  const next  = light ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", next === "light" ? "light" : "");
  localStorage.setItem("lm_theme", next);
  const btn = document.getElementById("themeBtn");
  if (btn) btn.textContent = next === "light" ? "🌙" : "☀️";
}

function avatarHTML(user, size = 32) {
  const letter = (user.display_name || user.username || "?")[0].toUpperCase();
  const bg     = user.avatar_url
    ? `style="background:none"`
    : "";
  return `
    <div class="avatar" style="width:${size}px;height:${size}px;font-size:${Math.floor(size*0.4)}px"
         onclick="event.stopPropagation();window.location.href='profile.html?u=${user.username}'">
      ${user.avatar_url
        ? `<img src="${user.avatar_url}" alt="${user.username}"
                onerror="this.style.display='none'">`
        : letter}
    </div>`;
}

function highlightCaption(text) {
  if (!text) return "";
  return text.replace(
    /#(\w+)/g,
    `<span class="post-hashtag"
           onclick="event.stopPropagation();searchTag('$1')">#$1</span>`
  );
}

function searchTag(tag) {
  window.location.href = `index.html?tag=${encodeURIComponent(tag)}`;
}

function postCardHTML(p) {
  const user   = getUser();
  const isOwn  = user && user.id === p.owner.id;
  const capFull = p.caption || "";
  const capShort = capFull.length > 100
    ? capFull.slice(0, 100) + "..."
    : capFull;

  return `
    <div class="post-card" id="post-${p.id}">
      <!-- Header -->
      <div class="post-header">
        ${avatarHTML(p.owner, 32)}
        <div class="post-owner-info">
          <div class="post-owner-name"
               onclick="window.location.href='profile.html?u=${p.owner.username}'">
            ${p.owner.username}
          </div>
          ${p.location ? `<div class="post-location">${p.location}</div>` : ""}
        </div>
        ${isOwn ? `
          <button class="post-more"
                  onclick="deletePost(${p.id})">···</button>` : ""}
      </div>

      <!-- Image -->
      <div class="post-image-wrap"
           ondblclick="quickLike(${p.id})"
           onclick="window.location.href='post.html?id=${p.id}'">
        <img src="${p.image_url}" alt="post"
             loading="lazy"
             onerror="this.src='https://via.placeholder.com/600x600?text=Image'"/>
      </div>

      <!-- Actions -->
      <div class="post-actions">
        <button class="post-action-btn ${p.liked ? 'liked' : ''}"
                id="like-btn-${p.id}"
                onclick="toggleLike(${p.id}, this)">
          ${p.liked ? "❤️" : "🤍"}
        </button>
        <button class="post-action-btn"
                onclick="window.location.href='post.html?id=${p.id}'">
          💬
        </button>
        <button class="post-action-btn post-save ${p.saved ? 'saved' : ''}"
                id="save-btn-${p.id}"
                onclick="toggleSave(${p.id}, this)">
          ${p.saved ? "🔖" : "📎"}
        </button>
      </div>

      <!-- Likes -->
      <div class="post-likes" id="likes-${p.id}">
        ${p.like_count.toLocaleString()} like${p.like_count !== 1 ? "s" : ""}
      </div>

      <!-- Caption -->
      ${capFull ? `
        <div class="post-caption">
          <strong onclick="window.location.href='profile.html?u=${p.owner.username}'">
            ${p.owner.username}
          </strong>
          ${highlightCaption(capShort)}
        </div>` : ""}

      <!-- Comments link -->
      ${p.comment_count > 0 ? `
        <div class="post-comments-link"
             onclick="window.location.href='post.html?id=${p.id}'">
          View all ${p.comment_count} comment${p.comment_count !== 1 ? "s" : ""}
        </div>` : ""}

      <!-- Time -->
      <div class="post-time">${timeAgo(p.created_at)}</div>
    </div>`;
}

async function toggleLike(id, btn) {
  if (!isLoggedIn()) { window.location.href = "login.html"; return; }
  const [, data] = await apiLikePost(id);
  btn.textContent = data.liked ? "❤️" : "🤍";
  btn.classList.toggle("liked", data.liked);
  const likesEl = document.getElementById(`likes-${id}`);
  if (likesEl) likesEl.textContent =
    `${data.like_count.toLocaleString()} like${data.like_count !== 1 ? "s" : ""}`;
}

async function quickLike(id) {
  if (!isLoggedIn()) return;
  const btn = document.getElementById(`like-btn-${id}`);
  if (btn && !btn.classList.contains("liked")) toggleLike(id, btn);
}

async function toggleSave(id, btn) {
  if (!isLoggedIn()) { window.location.href = "login.html"; return; }
  const [, data] = await apiSavePost(id);
  btn.textContent = data.saved ? "🔖" : "📎";
  btn.classList.toggle("saved", data.saved);
  showToast(data.saved ? "Saved" : "Removed from saved");
}

async function deletePost(id) {
  if (!confirm("Delete this post?")) return;
  const status = await apiDeletePost(id);
  if (status === 204) {
    document.getElementById(`post-${id}`)?.remove();
    showToast("Post deleted");
  }
}

function logout() {
  clearAuth();
  window.location.href = "login.html";
}