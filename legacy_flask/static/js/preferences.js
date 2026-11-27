(() => {
  "use strict";
  const root = document.querySelector("[data-preferences-root]");
  if (!root) return;
  const STORAGE_KEY = "netflix-content-intelligence.preferences.v1";
  const genreInputs = [...root.querySelectorAll('input[name="genres"]')];
  const typeInputs = [...root.querySelectorAll('input[name="types"]')];
  const results = document.getElementById("preference-results");
  const status = document.getElementById("recommendation-status");
  const message = document.getElementById("preference-message");

  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const renderCard = (item) => {
    const card = element("article", "content-card");
    const poster = element("a", "poster-wrap");
    poster.href = `/content/${encodeURIComponent(item.content_id)}`;
    const image = element("img", "poster-image");
    image.src = item.Image || item.Poster || "/static/images/poster-placeholder.svg";
    image.dataset.fallback = item.Image && item.Poster && item.Image !== item.Poster ? item.Poster : "";
    image.dataset.placeholder = "/static/images/poster-placeholder.svg";
    image.alt = `Artwork for ${item.Title || "title"}`;
    image.loading = "lazy";
    image.addEventListener("error", () => {
      if (image.dataset.fallback && image.dataset.fallbackUsed !== "1") { image.dataset.fallbackUsed = "1"; image.src = image.dataset.fallback; }
      else if (image.dataset.placeholderUsed !== "1") { image.dataset.placeholderUsed = "1"; image.src = "/static/images/poster-placeholder.svg"; }
      else image.classList.add("image-unavailable");
    });
    poster.append(image);
    if (item["IMDb Score"] != null) poster.append(element("span", "poster-rating", `★ ${Number(item["IMDb Score"]).toFixed(1)}`));
    card.append(poster);
    const info = element("div", "content-card-info");
    const row = element("div", "content-card-title-row");
    const title = element("a", "content-card-title", item.Title || "Untitled");
    title.href = poster.href;
    row.append(title, element("span", "type-pill", item["Series or Movie"] || "Title"));
    info.append(row);
    info.append(element("p", "card-meta", [item["Release Year"] || "Year n/a", (item.Genre || "").split(",")[0]].filter(Boolean).join(" · ")));
    info.append(element("div", "similarity-meta", `${Number(item.preference_match_score || 0).toFixed(1)}% preference match score`));
    const reasons = element("div", "recommendation-reasons");
    (item.preference_reasons || []).forEach((reason) => reasons.append(element("span", "", reason)));
    info.append(reasons);
    const save = element("button", "watchlist-button", "＋ Add to My List");
    save.type = "button"; save.dataset.watchlistToggle = String(item.content_id); save.setAttribute("aria-pressed", "false");
    info.append(save);
    card.append(info);
    return card;
  };
  const selected = (inputs) => inputs.filter((input) => input.checked).map((input) => input.value);
  const savePreferences = () => {
    const data = { genres: selected(genreInputs), types: selected(typeInputs) };
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(data)); } catch (_error) { /* Preference selection still works for this page. */ }
    return data;
  };
  const loadPreferences = () => {
    try {
      const data = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (!data) return;
      genreInputs.forEach((input) => { input.checked = Array.isArray(data.genres) && data.genres.includes(input.value); });
      if (Array.isArray(data.types)) typeInputs.forEach((input) => { input.checked = data.types.includes(input.value); });
    } catch (_error) { /* Ignore malformed local browser data. */ }
  };
  const run = async () => {
    const preferences = savePreferences();
    if (!preferences.types.length) {
      status.textContent = "Select at least one content type to continue.";
      return;
    }
    status.textContent = "Ranking titles against your selected preferences…";
    results.replaceChildren();
    const params = new URLSearchParams({ genres: preferences.genres.join(","), types: preferences.types.join(","), limit: "18" });
    try {
      const response = await fetch(`/api/recommendations/personalized?${params.toString()}`);
      const payload = await response.json();
      if (!response.ok || !payload.success) throw new Error(payload.message || "Recommendations are unavailable.");
      const items = payload.data?.items || [];
      items.forEach((item) => results.append(renderCard(item)));
      status.textContent = items.length ? `${items.length} catalog matches based on your selections.` : "No matches found. Try selecting more genres or both content types.";
      message.textContent = `Saved ${preferences.genres.length} genre preference${preferences.genres.length === 1 ? "" : "s"} in this browser.`;
      document.dispatchEvent(new CustomEvent("watchlist:changed"));
    } catch (error) { status.textContent = error.message || "Could not load recommendations. Check the server connection."; }
  };

  loadPreferences();
  document.getElementById("apply-preferences")?.addEventListener("click", run);
  document.getElementById("clear-preferences")?.addEventListener("click", () => {
    genreInputs.forEach((input) => { input.checked = false; });
    savePreferences(); results.replaceChildren(); status.textContent = "Preferences cleared. Choose genres and content types.";
  });
  try { if (localStorage.getItem(STORAGE_KEY)) run(); } catch (_error) { /* Start with in-page defaults when storage is blocked. */ }
})();
