const realtimePath = "/realtime";

if (window.location.pathname === realtimePath) {
  window.setInterval(() => {
    window.location.reload();
  }, 60000);
}

document.querySelectorAll(".paper-order").forEach((button) => {
  button.addEventListener("click", async () => {
    const symbol = button.dataset.symbol;
    const price = Number(button.dataset.price);
    button.disabled = true;
    try {
      await fetch("/api/paper-orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          symbol,
          side: "interest",
          quantity: 1,
          price,
        }),
      });
      button.textContent = "기록";
    } catch {
      button.textContent = "오류";
      button.disabled = false;
    }
  });
});

document.querySelectorAll(".preset-card").forEach((card) => {
  card.addEventListener("click", () => {
    const condition = card.dataset.condition;
    const input = document.querySelector("#condition-input");
    if (input && condition) {
      input.value = condition;
      document.querySelectorAll(".preset-card").forEach((item) => item.classList.remove("selected"));
      card.classList.add("selected");
      document.querySelector("#screener-form")?.submit();
    }
  });
});

document.querySelectorAll("[data-relax]").forEach((button) => {
  button.addEventListener("click", () => {
    const form = document.querySelector("#screener-form");
    if (!form) return;
    const action = button.dataset.relax;
    if (action === "volume") {
      form.querySelector("[name='require_volume_increase']")?.removeAttribute("checked");
    }
    if (action === "rsi") {
      const min = form.querySelector("[name='rsi_min']");
      const max = form.querySelector("[name='rsi_max']");
      if (min) min.value = "0";
      if (max) max.value = "100";
    }
    if (action === "period") {
      const period = form.querySelector("[name='ma_period']");
      if (period) period.value = "10";
    }
    if (action === "market") {
      const symbols = form.querySelector("[name='symbols']");
      if (symbols) symbols.value = "";
    }
    form.submit();
  });
});

const scannerDataElement = document.querySelector("#scanner-data");
const scannerRows = scannerDataElement ? JSON.parse(scannerDataElement.textContent || "[]") : [];
const modal = document.querySelector("#detail-modal");

document.querySelectorAll(".detail-button").forEach((button) => {
  button.addEventListener("click", () => {
    const row = scannerRows[Number(button.dataset.index)];
    if (!row || !modal) return;
    renderDetailModal(row);
    if (typeof modal.showModal === "function") {
      modal.showModal();
    } else {
      modal.setAttribute("open", "open");
    }
  });
});

document.querySelector(".modal-close")?.addEventListener("click", () => {
  if (modal && typeof modal.close === "function") {
    modal.close();
  } else {
    modal?.removeAttribute("open");
  }
});

function renderDetailModal(row) {
  document.querySelector("#modal-title").textContent = `${row.name} ${row.symbol} 조건 검증`;
  document.querySelector("#modal-meta").innerHTML = `
    <span>선택 전략: ${conditionName(row.condition)}</span>
    <span>전략 점수: ${Math.round(row.score)}점 · ${row.verdict}</span>
    <span>데이터 기준일: ${row.data_date || "-"}</span>
    <span>사용 데이터: ${row.data_source || "실제 Toss API"}</span>
  `;
  const pass = row.condition_checks.filter((check) => check.status === "pass");
  const warnings = row.condition_checks.filter((check) => check.status !== "pass");
  document.querySelector("#modal-pass").innerHTML = pass.map(renderCheck).join("") || "<p class='muted'>통과 조건이 없습니다.</p>";
  document.querySelector("#modal-warn").innerHTML = warnings.map(renderCheck).join("") || "<p class='muted'>주의 조건이 없습니다.</p>";
  drawBreakoutChart(row);
}

function renderCheck(check) {
  const mark = check.status === "pass" ? "✓" : check.status === "warn" ? "!" : "·";
  return `
    <article class="check-row ${check.status}">
      <strong>${mark} ${check.title}</strong>
      <p>${check.summary || ""}</p>
      ${check.actual ? `<p>${check.actual}</p>` : ""}
      ${check.benchmark ? `<p>${check.benchmark}</p>` : ""}
      ${check.detail ? `<small>${check.detail}</small>` : ""}
    </article>
  `;
}

function conditionName(condition) {
  const names = {
    ma5_breakout: "5일선 돌파",
    ma5_prebreakout: "5일선 돌파 임박",
    pullback: "눌림목",
    rebound: "반등",
    bottom: "바닥 확인",
    price_breakout: "가격 박스 돌파",
    volatility_squeeze: "변동성 수축",
    momentum_trend: "모멘텀 추세",
    volume_accumulation: "거래량 축적",
    ichimoku_bullish: "일목 추세",
    mean_reversion: "평균회귀 후보",
  };
  return names[condition] || condition;
}

function drawBreakoutChart(row) {
  const target = document.querySelector("#breakout-chart");
  const points = row.chart_points || [];
  if (!target || points.length === 0) {
    target.innerHTML = "<p class='muted'>차트 데이터를 표시할 수 없습니다.</p>";
    return;
  }
  const width = 820;
  const height = 280;
  const pad = 28;
  const values = points.flatMap((point) => [point.high, point.low, point.ma5, point.ma20, point.ma60, point.ma120]);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const xStep = (width - pad * 2) / Math.max(points.length - 1, 1);
  const y = (value) => height - pad - ((value - min) / Math.max(max - min, 1)) * (height - pad * 2);
  const x = (index) => pad + index * xStep;
  const line = (key) => points.map((point, index) => `${x(index)},${y(point[key])}`).join(" ");
  const candles = points
    .map((point, index) => {
      const cx = x(index);
      const up = point.close >= point.open;
      const color = up ? "#147d72" : "#b13a32";
      const bodyY = Math.min(y(point.open), y(point.close));
      const bodyHeight = Math.max(Math.abs(y(point.open) - y(point.close)), 2);
      return `
        <line x1="${cx}" y1="${y(point.high)}" x2="${cx}" y2="${y(point.low)}" stroke="${color}" stroke-width="1" />
        <rect x="${cx - 4}" y="${bodyY}" width="8" height="${bodyHeight}" fill="${color}" rx="1" />
      `;
    })
    .join("");
  const markerPoint = points.find((point) => point.breakout) || points[points.length - 1];
  const markerIndex = points.indexOf(markerPoint);
  const marker = row.breakout_marker
    ? `
      <circle cx="${x(markerIndex)}" cy="${y(markerPoint.ma5)}" r="5" fill="#a96f00" />
      <text x="${x(markerIndex) + 8}" y="${y(markerPoint.ma5) - 8}" fill="#a96f00" font-size="12">5일선 돌파</text>
      <text x="${x(markerIndex) + 8}" y="${y(markerPoint.ma5) + 8}" fill="#69726b" font-size="11">${row.breakout_marker.date} · ${Math.round(row.breakout_marker.price).toLocaleString()}</text>
    `
    : "";
  target.innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="캔들, 5일선, 20일선, 60일선, 120일선, 돌파 지점">
      <rect x="0" y="0" width="${width}" height="${height}" fill="#ffffff" />
      ${candles}
      <polyline points="${line("ma5")}" fill="none" stroke="#147d72" stroke-width="2" />
      <polyline points="${line("ma20")}" fill="none" stroke="#6f4ca1" stroke-width="2" />
      <polyline points="${line("ma60")}" fill="none" stroke="#a96f00" stroke-width="1.5" />
      <polyline points="${line("ma120")}" fill="none" stroke="#69726b" stroke-width="1.5" />
      ${marker}
      <text x="${pad}" y="18" fill="#147d72" font-size="12">5일 이동평균선</text>
      <text x="${pad + 120}" y="18" fill="#6f4ca1" font-size="12">20일 이동평균선</text>
      <text x="${pad + 245}" y="18" fill="#a96f00" font-size="12">60일선</text>
      <text x="${pad + 310}" y="18" fill="#69726b" font-size="12">120일선</text>
    </svg>
  `;
}
