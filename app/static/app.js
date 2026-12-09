const $ = s => document.querySelector(s);
const KEY = "aroundme.prefs.v2", LOC = "aroundme.loc", FB = "aroundme.feedback.v1";
const LEVELS = [0, 3, 5], LABEL = {0: "off", 3: "like", 5: "love"};
let meta, prefs, draft, loc, map, layer, markers = {}, rows = [];
let feedback = {}, watchId = null, lastFetch = null, alerted = new Set(JSON.parse(sessionStorage.getItem("alerted") || "[]"));

const load = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const catById = id => meta.categories.find(c => c.id === id);

async function init() {
  meta = await (await fetch("/api/categories")).json();
  prefs = load(KEY); loc = load(LOC); feedback = load(FB) || {};
  prefs ? showApp() : showOnboarding();
  $("#edit").onclick = showOnboarding;
  $("#go").onclick = searchCity;
  $("#q").onkeydown = e => e.key === "Enter" && searchCity();
  $("#gps").onclick = useGps;
  $("#radius").onchange = () => refresh();
  $("#live").onclick = toggleLive;
  $("#lreset").onclick = () => { if (confirm("Forget everything I learned from your 👍 👎 ✅?")) {
    feedback = {}; saveFb(); renderLearned(); if (loc) refresh(); } };
  renderLearned();
}

/* ---------- preferences: category > diet > specific tastes ---------- */
function showOnboarding() {
  $("#app").hidden = true; $("#onboard").hidden = false;
  draft = JSON.parse(JSON.stringify(prefs || {categories: {}, diet: "any", items: {}, custom: {}}));
  const cats = $("#cats"); cats.innerHTML = "";
  meta.categories.forEach(c => {
    const el = document.createElement("div"); el.dataset.id = c.id;
    const paint = () => { const w = draft.categories[c.id] || 0; el.className = "cat" + (w ? " l" + w : "");
      el.innerHTML = `<span class="e">${c.emoji}</span>${esc(c.label)}<div class="lv">${LABEL[w]}</div>`; };
    el.onclick = () => { const w = draft.categories[c.id] || 0;
      draft.categories[c.id] = LEVELS[(LEVELS.indexOf(w) + 1) % 3]; paint(); renderDeep(); };
    paint(); cats.appendChild(el);
  });
  renderDeep();
  $("#save").onclick = () => {
    const picked = Object.keys(draft.categories).filter(k => draft.categories[k] > 0);
    if (!picked.length) { $("#err").textContent = "Pick at least one thing you like."; return; }
    const keep = o => Object.fromEntries(Object.entries(o).filter(([k]) => picked.includes(k)));
    prefs = {categories: Object.fromEntries(picked.map(k => [k, draft.categories[k]])),
             diet: draft.diet, items: keep(draft.items), custom: keep(draft.custom)};
    localStorage.setItem(KEY, JSON.stringify(prefs));
    $("#err").textContent = ""; showApp();
  };
}

function renderDeep() {
  const box = $("#deep"), picked = meta.categories.filter(c => (draft.categories[c.id] || 0) > 0);
  const focusId = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.add;
  box.innerHTML = "";
  if (!picked.length) return;
  box.insertAdjacentHTML("beforeend", `<p class="step">Step 2: go deeper. Tell us what exactly you enjoy.</p>`);
  if (picked.some(c => c.diet)) {
    const d = document.createElement("div"); d.className = "deep";
    d.innerHTML = `<h3>🥗 Food preference</h3><div class="chips"></div>`;
    meta.diets.forEach(x => {
      const c = document.createElement("span"); c.className = "chip" + (draft.diet === x.id ? " on" : "");
      c.textContent = x.label; c.onclick = () => { draft.diet = x.id; renderDeep(); };
      d.querySelector(".chips").appendChild(c);
    });
    box.appendChild(d);
  }
  picked.forEach(cat => {
    const d = document.createElement("div"); d.className = "deep";
    d.innerHTML = `<h3>${cat.emoji} ${esc(cat.label)}</h3><h4>Pick any</h4><div class="chips items"></div>
      <h4>Anything specific? e.g. ${cat.id === "restaurant" ? "“chicken wings”, “hyderabadi biryani”" : "type your own"}</h4>
      <div class="chips custom"></div>
      <div class="add"><input data-add="${cat.id}" placeholder="Type a taste and press Enter" maxlength="60"><button>Add</button></div>`;
    const sel = draft.items[cat.id] = draft.items[cat.id] || [];
    const hideNonVeg = cat.diet && (draft.diet === "veg" || draft.diet === "vegan");
    (meta.items[cat.id] || []).filter(i => !(hideNonVeg && i.diet === "nonveg")).forEach(i => {
      const c = document.createElement("span"); c.className = "chip" + (sel.includes(i.id) ? " on" : "");
      c.textContent = i.label;
      c.onclick = () => { const k = sel.indexOf(i.id); k < 0 ? sel.push(i.id) : sel.splice(k, 1); c.classList.toggle("on"); };
      d.querySelector(".items").appendChild(c);
    });
    const cu = draft.custom[cat.id] = draft.custom[cat.id] || [];
    cu.forEach((t, k) => { const c = document.createElement("span"); c.className = "chip on x"; c.textContent = t;
      c.onclick = () => { cu.splice(k, 1); renderDeep(); }; d.querySelector(".custom").appendChild(c); });
    const input = d.querySelector("input"), add = () => { const t = input.value.trim();
      if (t && !cu.includes(t) && cu.length < 10) cu.push(t); renderDeep(); };
    d.querySelector(".add button").onclick = add;
    input.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); add(); } };
    box.appendChild(d);
  });
  if (focusId) { const el = box.querySelector(`input[data-add="${focusId}"]`); el && el.focus(); }
}

/* ---------- app ---------- */
function showApp() {
  $("#onboard").hidden = true; $("#app").hidden = false;
  if (!map) {
    map = L.map("map").setView([20, 0], 2);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      {maxZoom: 19, attribution: "© OpenStreetMap contributors"}).addTo(map);
    layer = L.layerGroup().addTo(map);
  }
  setTimeout(() => map.invalidateSize(), 50);
  loc ? refresh() : ($("#status").textContent = "Search a city, tap 📍, or turn on Live to get recommendations.");
}

async function searchCity() {
  const q = $("#q").value.trim(); if (!q) return;
  $("#status").textContent = "Finding location…";
  const r = (await (await fetch("/api/geocode?q=" + encodeURIComponent(q))).json()).results;
  if (!r || !r.length) { $("#status").textContent = "No such place found."; return; }
  setLoc(r[0].lat, r[0].lon, r[0].name.split(",").slice(0, 2).join(","));
}

function useGps() {
  if (!navigator.geolocation) return alert("Geolocation not available");
  $("#status").textContent = "Locating you…";
  navigator.geolocation.getCurrentPosition(
    p => setLoc(p.coords.latitude, p.coords.longitude, "Your location"),
    e => $("#status").textContent = "Couldn't get location (" + e.message + "). Search a city instead.");
}

function setLoc(lat, lon, name) {
  loc = {lat, lon, name};
  localStorage.setItem(LOC, JSON.stringify(loc));
  if ($("#app").hidden) showApp(); else refresh();
}

async function refresh(quiet = false) {
  $("#where").textContent = loc.name;
  $("#status").textContent = "Finding places you'll like…";
  lastFetch = {lat: loc.lat, lon: loc.lon, t: Date.now()};
  const radius = +$("#radius").value;
  try {
    const d = await (await fetch("/api/recommend", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({lat: loc.lat, lon: loc.lon, radius, prefs: {...prefs, learn: learnPayload()}})})).json();
    if (d.error) throw new Error(d.error);
    rows = d.results; render(rows, radius);
    if (watchId !== null) alertNew(rows);
  } catch (e) { $("#status").textContent = "Error: " + e.message; }
}

function render(list, radius) {
  const ol = $("#list"); ol.innerHTML = ""; layer.clearLayers(); markers = {};
  map.setView([loc.lat, loc.lon], radius > 3000 ? 13 : radius > 1000 ? 14 : 15);
  L.circleMarker([loc.lat, loc.lon], {radius: 8, color: "#4aa3ff", fillOpacity: .9}).addTo(layer).bindTooltip("You");
  L.circle([loc.lat, loc.lon], {radius, color: "#4aa3ff", weight: 1, fill: false}).addTo(layer);
  const hits = list.filter(r => r.matched.length).length;
  $("#status").textContent = list.length
    ? `${list.length} recommendations` + (hits ? ` · ${hits} match your specific tastes` : "")
    : "Nothing found. Try a bigger radius, more interests, or a less strict food preference.";
  list.forEach(r => {
    const li = document.createElement("li");
    const dist = r.distance_m >= 1000 ? (r.distance_m / 1000).toFixed(1) + " km" : r.distance_m + " m";
    li.innerHTML = `<div class="t"><span>${r.emoji} ${esc(r.name)}</span><span class="sc">${r.score}</span></div>
      <div class="m">${esc(r.label)}${r.cuisine ? " · " + esc(r.cuisine) : ""} · ${dist}${r.address ? " · " + esc(r.address) : ""}</div>
      ${r.opening_hours ? `<div class="m">🕒 ${esc(r.opening_hours)}</div>` : ""}
      <div class="why">✓ ${r.reasons.map(esc).join("<br>✓ ")}</div>
      ${/^https?:\/\//.test(r.website || "") ? `<a href="${esc(r.website)}" target="_blank" rel="noopener">website</a>` : ""}
      <div class="acts">
        <button data-s="like" title="I like this kind of place">👍</button>
        <button data-s="dislike" title="Not for me, hide it">👎</button>
        <button data-s="visited" class="vis" title="I've been here">✅ been</button>
      </div>`;
    li.querySelectorAll(".acts button").forEach(b => b.onclick = e => { e.stopPropagation(); rate(r, b.dataset.s); });
    paintActs(li, r);
    const m = L.marker([r.lat, r.lon]).addTo(layer).bindPopup(`<b>${esc(r.name)}</b><br>${esc(r.label)}`);
    markers[r.id] = m;
    li.onclick = () => focusPlace(r, li);
    r._li = li; ol.appendChild(li);
  });
}

function focusPlace(r, li) {
  map.setView([r.lat, r.lon], 17); markers[r.id] && markers[r.id].openPopup();
  document.querySelectorAll("#list li.sel").forEach(x => x.classList.remove("sel"));
  (li || r._li) && (li || r._li).classList.add("sel");
  (li || r._li) && (li || r._li).scrollIntoView({block: "nearest"});
}

/* ---------- live mode: follow the user, alert on strong matches ---------- */
function toggleLive() {
  if (watchId !== null) { navigator.geolocation.clearWatch(watchId); watchId = null; setLive(false); return; }
  if (!navigator.geolocation) return alert("Geolocation not available in this browser");
  if (!prefs) return;
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission();
  setLive(true); $("#status").textContent = "Live: waiting for your location…";
  watchId = navigator.geolocation.watchPosition(onPosition,
    e => { $("#status").textContent = "Live location unavailable (" + e.message + ")."; navigator.geolocation.clearWatch(watchId); watchId = null; setLive(false); },
    {enableHighAccuracy: false, maximumAge: 15000, timeout: 30000});
}
const setLive = on => { $("#live").textContent = "Live: " + (on ? "on" : "off"); $("#live").classList.toggle("on", on); };

function distM(a, b) { const R = 6371000, r = x => x * Math.PI / 180;
  const h = Math.sin(r(b.lat - a.lat) / 2) ** 2 + Math.cos(r(a.lat)) * Math.cos(r(b.lat)) * Math.sin(r(b.lon - a.lon) / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h)); }

function onPosition(p) {
  const here = {lat: p.coords.latitude, lon: p.coords.longitude};
  loc = {...here, name: "Your location (live)"};
  const moved = !lastFetch || distM(lastFetch, here) > 150 || Date.now() - lastFetch.t > 5 * 60000;
  if (!moved) return;
  if ($("#app").hidden) showApp();
  refresh();
}

function alertNew(list) {
  const fresh = list.filter(r => !alerted.has(r.id) && ((r.matched.length && r.score >= 60) || r.score >= 85)).slice(0, 3);
  fresh.forEach(r => {
    alerted.add(r.id);
    const dist = r.distance_m >= 1000 ? (r.distance_m / 1000).toFixed(1) + " km" : r.distance_m + " m";
    const why = r.matched.length ? "Matches your taste: " + r.matched.join(", ") : r.reasons[0];
    toast(`${r.emoji} ${r.name} · ${dist}`, why, () => focusPlace(r));
    if ("Notification" in window && Notification.permission === "granted")
      new Notification(`${r.name} is ${dist} away`, {body: why});
  });
  sessionStorage.setItem("alerted", JSON.stringify([...alerted]));
}

function toast(title, body, onclick) {
  const t = document.createElement("div"); t.className = "toast";
  t.innerHTML = `<b>${esc(title)}</b><span>${esc(body)}</span>`;
  t.onclick = () => { onclick(); t.remove(); };
  $("#toasts").appendChild(t); setTimeout(() => t.remove(), 25000);
}

/* ---------- learning from feedback ---------- */
const saveFb = () => localStorage.setItem(FB, JSON.stringify(feedback));

function paintActs(li, r) {
  const s = (feedback[r.id] || {}).s || (r.visited ? "visited" : "");
  li.querySelectorAll(".acts button").forEach(b => b.classList.toggle("on", b.dataset.s === s));
  li.classList.toggle("seen", s === "visited");
}

function rate(r, state) {
  if ((feedback[r.id] || {}).s === state) delete feedback[r.id];
  else feedback[r.id] = {s: state, cat: r.category, name: r.name, t: Date.now(),
    cuisine: (r.cuisine || "").split(",").map(x => x.trim().toLowerCase()).filter(Boolean)};
  saveFb(); renderLearned();
  if (state === "dislike" && feedback[r.id]) {           // hide it right away
    r._li.remove(); markers[r.id] && layer.removeLayer(markers[r.id]);
    rows = rows.filter(x => x.id !== r.id);
    $("#status").textContent = `${rows.length} recommendations`;
  } else paintActs(r._li, r);
}

/* Turn the ratings into numbers the server adds to each place's score */
function learnPayload() {
  const cat = {}, taste = {}, hidden = [], visited = [];
  const add = (o, k, v) => { o[k] = (o[k] || 0) + v; };
  for (const [id, f] of Object.entries(feedback)) {
    const [c, t] = f.s === "like" ? [3, 2] : f.s === "dislike" ? [-4, -3] : [1, 1];
    add(cat, f.cat, c); (f.cuisine || []).slice(0, 3).forEach(x => add(taste, x, t));
    if (f.s === "dislike") hidden.push(id);
    if (f.s === "visited") visited.push(id);
  }
  const clamp = (o, lo, hi) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Math.max(lo, Math.min(hi, v))]));
  return {cat: clamp(cat, -16, 12), taste: clamp(taste, -10, 8), hidden, visited};
}

function renderLearned() {
  const n = Object.keys(feedback).length, p = learnPayload();
  $("#lsum").textContent = n ? `What I've learned (${n} rating${n > 1 ? "s" : ""})` : "What I've learned";
  const top = (o, sign) => Object.entries(o).filter(([, v]) => v * sign > 0).sort((a, b) => sign * (b[1] - a[1])).slice(0, 4);
  const cname = k => (catById(k) || {label: k}).label;
  const line = (title, arr, f) => arr.length ? `<div>${title} ${arr.map(([k]) => `<b>${esc(f(k))}</b>`).join(", ")}</div>` : "";
  $("#lbody").innerHTML = n
    ? line("👍 Leaning towards:", [...top(p.cat, 1), ...top(p.taste, 1)], k => catById(k) ? cname(k) : k)
      + line("👎 Leaning away from:", [...top(p.cat, -1), ...top(p.taste, -1)], k => catById(k) ? cname(k) : k)
      + `<div>${p.hidden.length} hidden · ${p.visited.length} visited</div>`
    : "Tap 👍 👎 ✅ on places. Likes lift similar places, dislikes hide that place and lower similar ones, and visited places drop down so you see new ones.";
}
init();
