(() => {
  "use strict";

  const STORAGE_KEY = "netflix-content-intelligence.my-list.v1";
  const menuButton = document.getElementById("mobile-menu");
  const primaryNav = document.getElementById("primary-nav");

  if (menuButton && primaryNav) {
    const closeMenu = () => {
      primaryNav.classList.remove("nav-open");
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.setAttribute("aria-label", "Open navigation");
    };
    menuButton.addEventListener("click", () => {
      const open = primaryNav.classList.toggle("nav-open");
      menuButton.setAttribute("aria-expanded", String(open));
      menuButton.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
    });
    primaryNav.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
    document.addEventListener("click", (event) => {
      if (window.innerWidth <= 900 && primaryNav.classList.contains("nav-open")
        && !primaryNav.contains(event.target) && !menuButton.contains(event.target)) closeMenu();
    });
    window.addEventListener("resize", () => { if (window.innerWidth > 900) closeMenu(); });
  }

  const readList = () => {
    try {
      const parsed = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(parsed) ? [...new Set(parsed.map(Number).filter((id) => Number.isInteger(id) && id > 0))] : [];
    } catch (_error) { return []; }
  };
  const writeList = (ids) => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify([...new Set(ids)])); }
    catch (_error) { window.alert("Browser storage is unavailable. Your list could not be saved."); }
    updateWatchlistButtons();
    document.dispatchEvent(new CustomEvent("watchlist:changed"));
  };
  const updateWatchlistButtons = () => {
    const ids = new Set(readList());
    document.querySelectorAll("[data-watchlist-toggle]").forEach((button) => {
      const saved = ids.has(Number(button.dataset.watchlistToggle));
      button.setAttribute("aria-pressed", String(saved));
      button.classList.toggle("is-saved", saved);
      button.textContent = saved ? "✓ Saved to My List" : "＋ Add to My List";
    });
    const count = document.getElementById("watchlist-count");
    if (count) count.textContent = String(ids.size);
  };

  document.addEventListener("watchlist:changed", updateWatchlistButtons);

  document.addEventListener("click", (event) => {
    const removeFilter = event.target.closest("[data-remove-filter]");
    if (removeFilter) {
      const params = new URLSearchParams(window.location.search);
      params.delete(removeFilter.dataset.removeFilter);
      params.delete("page");
      const query = params.toString();
      window.location.href = `${window.location.pathname}${query ? `?${query}` : ""}`;
      return;
    }
    const button = event.target.closest("[data-watchlist-toggle]");
    if (!button) return;
    const id = Number(button.dataset.watchlistToggle);
    const ids = readList();
    writeList(ids.includes(id) ? ids.filter((value) => value !== id) : [...ids, id]);
  });

  const bindImageFallback = (image) => {
    image.addEventListener("error", () => {
      if (image.dataset.fallback && image.dataset.fallbackUsed !== "1") {
        image.dataset.fallbackUsed = "1";
        image.src = image.dataset.fallback;
        return;
      }
      const placeholder = image.dataset.placeholder || "/static/images/poster-placeholder.svg";
      if (image.dataset.placeholderUsed !== "1") {
        image.dataset.placeholderUsed = "1";
        image.src = placeholder;
        return;
      }
      image.classList.add("image-unavailable");
    });
  };
  document.querySelectorAll(".poster-image, .detail-poster, .featured-backdrop").forEach(bindImageFallback);

  // Live search suggestions; a normal GET form remains available if fetch is unavailable.
  const searchInput = document.getElementById("global-search");
  const suggestions = document.getElementById("search-suggestions");
  let debounceHandle = null;
  if (searchInput && suggestions) {
    searchInput.addEventListener("input", () => {
      window.clearTimeout(debounceHandle);
      const query = searchInput.value.trim();
      if (query.length < 2) { suggestions.replaceChildren(); return; }
      debounceHandle = window.setTimeout(async () => {
        try {
          const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, { headers: { Accept: "application/json" } });
          if (!response.ok) return;
          const payload = await response.json();
          suggestions.replaceChildren();
          (payload.data?.suggestions || []).forEach((item) => {
            const option = document.createElement("option");
            option.value = item.title;
            suggestions.appendChild(option);
          });
        } catch (_error) { /* Search remains usable as form submission. */ }
      }, 220);
    });
  }

  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const createContentCard = (item) => {
    const article = element("article", "content-card");
    const link = element("a", "poster-wrap");
    link.href = `/content/${encodeURIComponent(item.content_id)}`;
    link.setAttribute("aria-label", `View details for ${item.Title || "title"}`);
    const image = element("img", "poster-image");
    image.src = item.Image || item.Poster || "/static/images/poster-placeholder.svg";
    image.dataset.fallback = item.Image && item.Poster && item.Image !== item.Poster ? item.Poster : "";
    image.dataset.placeholder = "/static/images/poster-placeholder.svg";
    image.alt = `Artwork for ${item.Title || "content"}`;
    image.loading = "lazy";
    bindImageFallback(image);
    link.append(image);
    if (item["IMDb Score"] !== null && item["IMDb Score"] !== undefined) link.append(element("span", "poster-rating", `★ ${Number(item["IMDb Score"]).toFixed(1)}`));
    article.append(link);
    const info = element("div", "content-card-info");
    const titleRow = element("div", "content-card-title-row");
    const title = element("a", "content-card-title", item.Title || "Untitled");
    title.href = `/content/${encodeURIComponent(item.content_id)}`;
    titleRow.append(title, element("span", "type-pill", item["Series or Movie"] || "Title"));
    info.append(titleRow);
    const genre = (item.Genre || "").split(",")[0].trim();
    info.append(element("p", "card-meta", [item["Release Year"] || "Year n/a", genre].filter(Boolean).join(" · ")));
    if (item.preference_match_score !== undefined) info.append(element("div", "similarity-meta", `${Number(item.preference_match_score).toFixed(1)}% preference match score`));
    if (Array.isArray(item.preference_reasons)) {
      const reasons = element("div", "recommendation-reasons");
      item.preference_reasons.forEach((reason) => reasons.append(element("span", "", reason)));
      info.append(reasons);
    }
    const toggle = element("button", "watchlist-button", "＋ Add to My List");
    toggle.type = "button";
    toggle.dataset.watchlistToggle = String(item.content_id);
    toggle.setAttribute("aria-pressed", "false");
    info.append(toggle);
    article.append(info);
    return article;
  };

  const listRoot = document.querySelector("[data-my-list-root]");
  if (listRoot) {
    const grid = document.getElementById("my-list-grid");
    const status = document.getElementById("my-list-status");
    const empty = document.getElementById("my-list-empty");
    const count = document.getElementById("my-list-count");
    const clearButton = document.getElementById("clear-my-list");
    const renderList = async () => {
      const ids = readList();
      count.textContent = `${ids.length} SAVED TITLE${ids.length === 1 ? "" : "S"}`;
      grid.replaceChildren();
      if (!ids.length) {
        status.textContent = "";
        empty.hidden = false;
        return;
      }
      empty.hidden = true;
      status.textContent = "Loading saved titles…";
      try {
        const response = await fetch(`/api/content?ids=${encodeURIComponent(ids.join(","))}`);
        if (!response.ok) throw new Error("Unable to load saved content.");
        const payload = await response.json();
        const records = payload.data || [];
        records.forEach((item) => grid.append(createContentCard(item)));
        status.textContent = `${records.length} saved title${records.length === 1 ? "" : "s"}`;
        empty.hidden = records.length > 0;
      } catch (_error) {
        status.textContent = "Saved titles could not be loaded. Check that the Flask server is running.";
      }
      updateWatchlistButtons();
    };
    clearButton?.addEventListener("click", () => {
      if (!readList().length) return;
      if (window.confirm("Remove every saved title from My List?")) writeList([]);
    });
    document.addEventListener("watchlist:changed", renderList);
    renderList();
  }

  updateWatchlistButtons();
})();
