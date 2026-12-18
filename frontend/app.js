"use strict";

const API = "/api/v1";
const PAGE_SIZE = 12;

const state = {
  token: localStorage.getItem("token") || null,
  user: JSON.parse(localStorage.getItem("user") || "null"),
  view: "browse",
  browsePage: 1,
  genres: [],
  platforms: [],
};

/* ---------------- Utilities ---------------- */

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function toast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  const res = await fetch(path, { ...options, headers });
  if (res.status === 204) return null;
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    if (res.status === 401) {
      setAuth(null, null);
      toast("Session expired. Please log in again.", "error");
    }
    const detail =
      data && data.detail
        ? typeof data.detail === "string"
          ? data.detail
          : "Validation error"
        : `Request failed (${res.status})`;
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return data;
}

function setAuth(token, user) {
  state.token = token;
  state.user = user;
  if (token) {
    localStorage.setItem("token", token);
    localStorage.setItem("user", JSON.stringify(user));
  } else {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
  }
  renderAuthArea();
}

/* ---------------- Navigation ---------------- */

function showView(name) {
  state.view = name;
  document.querySelectorAll(".view").forEach((v) => (v.hidden = true));
  document.getElementById(`view-${name}`).hidden = false;
  document.querySelectorAll(".nav-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.nav === name)
  );

  if (name === "browse") loadBrowse();
  if (name === "search") loadSearchView();
  if (name === "genres") loadGenres();
  if (name === "platforms") loadPlatforms();
  if (name === "profile") loadProfile();
}

/* ---------------- Auth UI ---------------- */

function renderAuthArea() {
  const area = document.getElementById("auth-area");
  const addBtn = document.getElementById("btn-add-title");
  if (state.token && state.user) {
    area.innerHTML = `
      <span class="user-chip" title="${esc(state.user.email)}">${esc(state.user.email)}</span>
      <button class="btn btn-ghost btn-sm" id="btn-profile">Profile</button>
      <button class="btn btn-primary btn-sm" id="btn-logout">Logout</button>`;
    area.querySelector("#btn-profile").onclick = () => showView("profile");
    area.querySelector("#btn-logout").onclick = () => {
      setAuth(null, null);
      toast("Logged out.", "success");
      showView("browse");
    };
    addBtn.hidden = false;
  } else {
    area.innerHTML = `<button class="btn btn-primary btn-sm" id="btn-login">Login</button>`;
    area.querySelector("#btn-login").onclick = () => showView("auth");
    addBtn.hidden = true;
  }
}

function setupAuthForms() {
  document.querySelectorAll("[data-auth-tab]").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("[data-auth-tab]").forEach((t) =>
        t.classList.toggle("active", t === tab)
      );
      const isLogin = tab.dataset.authTab === "login";
      document.getElementById("login-form").hidden = !isLogin;
      document.getElementById("register-form").hidden = isLogin;
    });
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const data = await api(`${API}/auth/login`, {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("login-email").value.trim(),
          password: document.getElementById("login-password").value,
        }),
      });
      setAuth(data.access_token, data.user);
      toast(`Welcome back, ${data.user.email}!`, "success");
      showView("browse");
    } catch (err) {
      toast(err.message, "error");
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const password = document.getElementById("register-password").value;
    const confirm = document.getElementById("register-confirm").value;
    if (password !== confirm) {
      toast("Passwords do not match.", "error");
      return;
    }
    try {
      const data = await api(`${API}/auth/register`, {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("register-email").value.trim(),
          password,
        }),
      });
      setAuth(data.access_token, data.user);
      toast("Account created. You are now logged in.", "success");
      showView("browse");
    } catch (err) {
      toast(err.message, "error");
    }
  });
}

/* ---------------- Titles ---------------- */

function titleCard(t) {
  const initials = (t.title || "?")
    .split(" ")
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();
  const genre = t.genre ? `<span class="tag">${esc(t.genre.name)}</span>` : "";
  const platform = t.platform
    ? `<span class="tag">${esc(t.platform.name)}</span>`
    : "";
  const year = t.release_year
    ? `<span class="tag">${esc(t.release_year)}</span>`
    : "";
  const rating =
    t.rating != null ? `<span class="tag rating">★ ${esc(Number(t.rating).toFixed(1))}</span>` : "";
  const featured = t.is_featured ? `<span class="tag featured">Featured</span>` : "";
  const desc = t.description
    ? `<p class="desc">${esc(t.description)}</p>`
    : "";
  return `
    <article class="card title-card" data-id="${t.id}">
      <div class="poster">${esc(initials)}</div>
      <h3>${esc(t.title)}</h3>
      <div class="meta">${featured}${rating}${year}${genre}${platform}</div>
      ${desc}
    </article>`;
}

function bindCardClicks(container, items) {
  container.querySelectorAll(".title-card").forEach((card) => {
    card.addEventListener("click", () => {
      const title = items.find((t) => String(t.id) === card.dataset.id);
      if (title) openDetail(title);
    });
  });
}

async function loadBrowse() {
  const grid = document.getElementById("browse-grid");
  const count = document.getElementById("browse-count");
  grid.innerHTML = `<p class="loading">Loading titles…</p>`;
  try {
    const skip = (state.browsePage - 1) * PAGE_SIZE;
    const items = await api(`${API}/titles/?skip=${skip}&limit=${PAGE_SIZE}`);
    if (!items.length && state.browsePage > 1) {
      state.browsePage -= 1;
      return loadBrowse();
    }
    grid.innerHTML = items.length
      ? items.map(titleCard).join("")
      : `<p class="empty">No titles yet. Use “Sync” or “+ Add Title” to populate the catalog.</p>`;
    bindCardClicks(grid, items);
    count.textContent = `Showing page ${state.browsePage} · ${items.length} title(s)`;
    document.getElementById("browse-page").textContent = `Page ${state.browsePage}`;
    document.getElementById("browse-prev").disabled = state.browsePage <= 1;
    document.getElementById("browse-next").disabled = items.length < PAGE_SIZE;
  } catch (err) {
    grid.innerHTML = `<p class="empty">Failed to load titles: ${esc(err.message)}</p>`;
  }
}

/* ---------------- Search ---------------- */

async function loadSearchView() {
  await ensureTaxonomy();
  fillSelect("f-genre", state.genres, "Any genre");
  fillSelect("f-platform", state.platforms, "Any platform");
  if (!document.getElementById("search-grid").dataset.loaded) {
    runSearch();
    document.getElementById("search-grid").dataset.loaded = "1";
  }
}

async function runSearch() {
  const grid = document.getElementById("search-grid");
  const empty = document.getElementById("search-empty");
  const params = new URLSearchParams();
  const set = (k, v) => {
    if (v !== "" && v != null) params.set(k, v);
  };
  set("query", document.getElementById("f-query").value.trim());
  set("genre_id", document.getElementById("f-genre").value);
  set("platform_id", document.getElementById("f-platform").value);
  set("release_year_min", document.getElementById("f-year-min").value);
  set("release_year_max", document.getElementById("f-year-max").value);
  set("rating_min", document.getElementById("f-rating-min").value);

  grid.innerHTML = `<p class="loading">Searching…</p>`;
  empty.hidden = true;
  try {
    const items = await api(`${API}/search/?${params.toString()}`);
    grid.innerHTML = items.map(titleCard).join("");
    bindCardClicks(grid, items);
    empty.hidden = items.length > 0;
  } catch (err) {
    grid.innerHTML = "";
    empty.hidden = false;
    empty.textContent = `Search failed: ${err.message}`;
  }
}

/* ---------------- Genres / Platforms ---------------- */

async function ensureTaxonomy() {
  if (!state.genres.length) state.genres = await api(`${API}/genres/`);
  if (!state.platforms.length) state.platforms = await api(`${API}/platforms/`);
}

function fillSelect(id, items, placeholder) {
  const select = document.getElementById(id);
  const current = select.value;
  select.innerHTML = `<option value="">${placeholder}</option>` +
    items.map((i) => `<option value="${i.id}">${esc(i.name)}</option>`).join("");
  if (current) select.value = current;
}

async function loadGenres() {
  const grid = document.getElementById("genres-grid");
  grid.innerHTML = `<p class="loading">Loading genres…</p>`;
  try {
    const items = await api(`${API}/genres/`);
    state.genres = items;
    grid.innerHTML = items.length
      ? items
          .map(
            (g) => `
        <div class="card chip-card">
          <h3>${esc(g.name)}</h3>
          <p>${esc(g.description || "No description available.")}</p>
        </div>`
          )
          .join("")
      : `<p class="empty">No genres found. Run a sync first.</p>`;
  } catch (err) {
    grid.innerHTML = `<p class="empty">Failed to load genres: ${esc(err.message)}</p>`;
  }
}

async function loadPlatforms() {
  const grid = document.getElementById("platforms-grid");
  grid.innerHTML = `<p class="loading">Loading platforms…</p>`;
  try {
    const items = await api(`${API}/platforms/`);
    state.platforms = items;
    grid.innerHTML = items.length
      ? items
          .map(
            (p) => `
        <div class="card chip-card">
          <h3>${esc(p.name)}</h3>
          <p>${esc(p.description || "No description available.")}</p>
          <span class="count">${esc(p.slug)}</span>
        </div>`
          )
          .join("")
      : `<p class="empty">No platforms found. Run a sync first.</p>`;
  } catch (err) {
    grid.innerHTML = `<p class="empty">Failed to load platforms: ${esc(err.message)}</p>`;
  }
}

/* ---------------- Profile ---------------- */

async function loadProfile() {
  const card = document.getElementById("profile-card");
  card.innerHTML = `<p class="loading">Loading profile…</p>`;
  try {
    const user = await api(`${API}/users/me`);
    card.innerHTML = `
      <div class="profile-row"><span class="k">ID</span><span>${esc(user.id)}</span></div>
      <div class="profile-row"><span class="k">Email</span><span>${esc(user.email)}</span></div>
      <div class="profile-row"><span class="k">Active</span><span>${user.is_active ? "Yes" : "No"}</span></div>
      <div class="profile-row"><span class="k">Superuser</span><span>${user.is_superuser ? "Yes" : "No"}</span></div>
      <div class="profile-row"><span class="k">Member since</span><span>${esc(
        new Date(user.created_at).toLocaleDateString()
      )}</span></div>`;
  } catch (err) {
    card.innerHTML = `<p class="empty">${esc(err.message)}</p>`;
  }
}

/* ---------------- Sync ---------------- */

async function triggerSync(force) {
  const status = document.getElementById("sync-status");
  status.textContent = "Starting…";
  try {
    const data = await api(`${API}/sync/${force ? "force" : "start"}`, {
      method: "POST",
    });
    status.textContent = data.message + " — refresh Browse shortly to see new titles.";
    toast(data.message, "success");
    state.browsePage = 1;
  } catch (err) {
    status.textContent = "";
    toast(err.message, "error");
  }
}

/* ---------------- Title form (create / edit) ---------------- */

function openModal(id) {
  document.getElementById(id).hidden = false;
}

function closeModal(id) {
  document.getElementById(id).hidden = true;
}

async function openTitleForm(title = null) {
  try {
    await ensureTaxonomy();
  } catch (err) {
    toast(err.message, "error");
    return;
  }
  fillSelect("tf-genre", state.genres, "None");
  fillSelect("tf-platform", state.platforms, "None");

  document.getElementById("title-form-heading").textContent = title
    ? "Edit Title"
    : "Add Title";
  document.getElementById("tf-id").value = title ? title.id : "";
  document.getElementById("tf-title").value = title?.title || "";
  document.getElementById("tf-original").value = title?.original_title || "";
  document.getElementById("tf-description").value = title?.description || "";
  document.getElementById("tf-year").value = title?.release_year || "";
  document.getElementById("tf-rating").value =
    title?.rating != null ? Number(title.rating) : "";
  document.getElementById("tf-duration").value = title?.duration_minutes || "";
  document.getElementById("tf-genre").value = title?.genre?.id || "";
  document.getElementById("tf-platform").value = title?.platform?.id || "";
  document.getElementById("tf-featured").checked = !!title?.is_featured;

  openModal("title-form-modal");
}

async function submitTitleForm(e) {
  e.preventDefault();
  const id = document.getElementById("tf-id").value;
  const genreId = document.getElementById("tf-genre").value;
  const platformId = document.getElementById("tf-platform").value;
  const payload = {
    title: document.getElementById("tf-title").value.trim(),
    original_title: document.getElementById("tf-original").value.trim() || null,
    description: document.getElementById("tf-description").value.trim() || null,
    release_year: document.getElementById("tf-year").value
      ? Number(document.getElementById("tf-year").value)
      : null,
    rating: document.getElementById("tf-rating").value
      ? Number(document.getElementById("tf-rating").value)
      : null,
    duration_minutes: document.getElementById("tf-duration").value
      ? Number(document.getElementById("tf-duration").value)
      : null,
    is_featured: document.getElementById("tf-featured").checked,
    genre_ids: genreId ? [Number(genreId)] : [],
    platform_ids: platformId ? [Number(platformId)] : [],
  };
  try {
    if (id) {
      await api(`${API}/titles/${id}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      toast("Title updated.", "success");
    } else {
      await api(`${API}/titles/`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      toast("Title created.", "success");
    }
    closeModal("title-form-modal");
    loadBrowse();
  } catch (err) {
    toast(err.message, "error");
  }
}

/* ---------------- Title detail ---------------- */

function openDetail(t) {
  const content = document.getElementById("title-detail-content");
  const initial = (t.title || "?")[0].toUpperCase();
  content.innerHTML = `
    <div class="modal-header">
      <h2>Title details</h2>
      <button class="icon-btn" data-close="title-detail-modal">&times;</button>
    </div>
    <div class="poster" style="height:160px;font-size:2.4rem;">${esc(initial)}</div>
    <h3 class="detail-title" style="margin-top:16px;">${esc(t.title)}</h3>
    <div class="detail-meta">
      ${t.is_featured ? `<span class="tag featured">Featured</span>` : ""}
      ${t.rating != null ? `<span class="tag rating">★ ${esc(Number(t.rating).toFixed(1))}</span>` : ""}
      ${t.release_year ? `<span class="tag">${esc(t.release_year)}</span>` : ""}
      ${t.duration_minutes ? `<span class="tag">${esc(t.duration_minutes)} min</span>` : ""}
      ${t.genre ? `<span class="tag">${esc(t.genre.name)}</span>` : ""}
      ${t.platform ? `<span class="tag">${esc(t.platform.name)}</span>` : ""}
    </div>
    <p class="detail-desc">${esc(t.description || "No description available.")}</p>
    <div class="detail-actions">
      ${
        state.token
          ? `<button class="btn btn-primary btn-sm" id="detail-edit">Edit</button>
             <button class="btn btn-danger btn-sm" id="detail-delete">Delete</button>`
          : `<span class="desc">Log in to edit or delete this title.</span>`
      }
    </div>`;
  openModal("title-detail-modal");

  const editBtn = content.querySelector("#detail-edit");
  if (editBtn) editBtn.onclick = () => {
    closeModal("title-detail-modal");
    openTitleForm(t);
  };

  const deleteBtn = content.querySelector("#detail-delete");
  if (deleteBtn) deleteBtn.onclick = async () => {
    if (!confirm(`Delete "${t.title}"?`)) return;
    try {
      await api(`${API}/titles/${t.id}`, { method: "DELETE" });
      toast("Title deleted.", "success");
      closeModal("title-detail-modal");
      loadBrowse();
    } catch (err) {
      toast(err.message, "error");
    }
  };
}

/* ---------------- Wiring ---------------- */

function setupGlobalHandlers() {
  document.querySelectorAll("[data-nav]").forEach((el) => {
    el.addEventListener("click", (e) => {
      e.preventDefault();
      showView(el.dataset.nav);
    });
  });

  document.querySelectorAll("[data-close]").forEach((el) => {
    el.addEventListener("click", () => closeModal(el.dataset.close));
  });

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) backdrop.hidden = true;
    });
  });

  document.getElementById("browse-prev").addEventListener("click", () => {
    if (state.browsePage > 1) {
      state.browsePage -= 1;
      loadBrowse();
    }
  });
  document.getElementById("browse-next").addEventListener("click", () => {
    state.browsePage += 1;
    loadBrowse();
  });

  document.getElementById("btn-add-title").addEventListener("click", () =>
    openTitleForm(null)
  );
  document.getElementById("title-form").addEventListener("submit", submitTitleForm);

  document.getElementById("search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runSearch();
  });
  document.getElementById("search-reset").addEventListener("click", () => {
    document.getElementById("search-form").reset();
    runSearch();
  });

  document.getElementById("btn-sync-start").addEventListener("click", () =>
    triggerSync(false)
  );
  document.getElementById("btn-sync-force").addEventListener("click", () =>
    triggerSync(true)
  );
}

function init() {
  setupGlobalHandlers();
  setupAuthForms();
  renderAuthArea();
  showView("browse");
}

document.addEventListener("DOMContentLoaded", init);
