(() => {
  "use strict";

  const payloadNode = document.getElementById("analytics-payload");
  if (!payloadNode) return;

  let analytics;
  try {
    analytics = JSON.parse(payloadNode.textContent);
  } catch (_error) {
    return;
  }

  if (!window.Chart) {
    document.querySelectorAll(".chart-card").forEach((card) => {
      const message = document.createElement("p");
      message.className = "chart-fallback-message";
      message.textContent = "Charts could not load. Check your internet connection and refresh the page.";
      card.querySelector(".chart-canvas")?.replaceChildren(message);
    });
    return;
  }

  Chart.defaults.color = "#a5a5b2";
  Chart.defaults.font.family = "'DM Sans', sans-serif";
  Chart.defaults.borderColor = "rgba(255,255,255,.075)";
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.boxWidth = 8;
  Chart.defaults.plugins.tooltip.backgroundColor = "#202027";
  Chart.defaults.plugins.tooltip.titleColor = "#ffffff";
  Chart.defaults.plugins.tooltip.bodyColor = "#d7d7df";
  Chart.defaults.plugins.tooltip.padding = 12;

  const accent = "#e50914";
  const secondary = "#8f91a4";
  const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { position: "bottom" } }
  };

  const createChart = (id, type, labels, values, options = {}) => {
    const canvas = document.getElementById(id);
    if (!canvas || !Array.isArray(labels) || !Array.isArray(values) || !values.length) return;
    new Chart(canvas, {
      type,
      data: {
        labels,
        datasets: [{
          label: options.label || "Titles",
          data: values,
          backgroundColor: options.colors || accent,
          borderColor: options.borderColor || accent,
          borderWidth: type === "line" ? 2 : 0,
          borderRadius: type === "bar" ? 5 : 0,
          fill: false,
          tension: .28,
          pointRadius: type === "line" ? 2 : 0
        }]
      },
      options: {
        ...baseOptions,
        indexAxis: options.indexAxis || "x",
        scales: type === "doughnut" ? {} : (options.indexAxis === "y" ? {
          x: { beginAtZero: true, grid: { color: "rgba(255,255,255,.06)" } },
          y: { grid: { display: false } }
        } : {
          x: { grid: { color: "rgba(255,255,255,.06)" } },
          y: { beginAtZero: true, grid: { color: "rgba(255,255,255,.06)" } }
        }),
        plugins: {
          ...baseOptions.plugins,
          legend: { display: type === "doughnut", position: "bottom" }
        },
        ...options.extra,
        onClick: (_event, elements) => {
          if (!elements.length || !options.drillParam) return;
          const selectedLabel = labels[elements[0].index];
          if (!selectedLabel || selectedLabel === "Other") return;
          const params = new URLSearchParams();
          if (options.drillParam === "imdb_range") {
            const bounds = selectedLabel.split(/[–-]/).map((part) => Number(part.trim()));
            if (bounds.length === 2 && bounds.every(Number.isFinite)) {
              params.set("min_rating", String(bounds[0]));
              params.set("max_rating", String(bounds[1]));
            }
          } else {
            params.set(options.drillParam, selectedLabel);
          }
          window.location.href = `/discover?${params.toString()}`;
        }
      }
    });
  };

  const palette = [accent, "#777b91", "#b1b3c3", "#565a70", "#d24a50", "#9295a8", "#3f4356", "#c77a7e", "#666b82", "#a8aabc"];
  const typeData = analytics.type_distribution || {};
  createChart("typeChart", "doughnut", typeData.labels, typeData.values, {
    drillParam: "type",
    colors: [accent, "#62677c", "#aeb1c1", "#373a48"],
    extra: { cutout: "72%" }
  });

  const genreDistribution = analytics.genre_distribution || {};
  createChart("genreDistributionChart", "doughnut", genreDistribution.labels, genreDistribution.values, {
    colors: palette,
    extra: { cutout: "68%" }
  });

  const genreData = analytics.top_genres || {};
  createChart("genreChart", "bar", genreData.labels, genreData.values, {
    drillParam: "genre",
    indexAxis: "y",
    colors: accent,
    extra: { plugins: { legend: { display: false } } }
  });

  const countryData = analytics.top_countries || {};
  createChart("countryChart", "bar", countryData.labels, countryData.values, {
    drillParam: "country",
    indexAxis: "y",
    colors: secondary,
    extra: { plugins: { legend: { display: false } } }
  });

  const yearData = analytics.release_years || {};
  createChart("yearChart", "line", yearData.labels, yearData.values, {
    drillParam: "year",
    colors: accent,
    extra: { plugins: { legend: { display: false } }, scales: { x: { ticks: { maxTicksLimit: 12 } }, y: { beginAtZero: true } } }
  });

  const additionsData = analytics.netflix_additions || {};
  createChart("additionsChart", "line", additionsData.labels, additionsData.values, {
    drillParam: "added_year",
    colors: secondary,
    extra: { plugins: { legend: { display: false } }, scales: { x: { ticks: { maxTicksLimit: 12 } }, y: { beginAtZero: true } } }
  });

  const ratingData = analytics.rating_distribution || {};
  createChart("ratingChart", "bar", ratingData.labels, ratingData.values, {
    drillParam: "imdb_range",
    colors: palette.slice(0, ratingData.labels?.length || 5),
    extra: { plugins: { legend: { display: false } } }
  });

  const contentRatingData = analytics.content_rating_distribution || {};
  createChart("contentRatingChart", "bar", contentRatingData.labels, contentRatingData.values, {
    drillParam: "view_rating",
    indexAxis: "y",
    colors: secondary,
    extra: { plugins: { legend: { display: false } } }
  });
})();
