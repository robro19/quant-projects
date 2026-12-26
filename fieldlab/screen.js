const $ = (s) => document.querySelector(s),
  fmt = (n, k = 2) => n.toFixed(k),
  pct = (n) => fmt(n) + "%",
  dollar = (n) => "$" + fmt(n),
  at = () => +$("#time").value;
const cfg = [
  [
    "Earnings",
    "Quarterly earnings",
    "Diluted EPS · USD",
    ["Last report", "Weighted median blend", "Adaptive blend"],
    1,
    "SEC filings",
    "Standalone quarterly EPS from 10-Q reports. Include period end, ticker, filing date, EPS and accession. At least eight filings per company.",
    "The blend takes 70% of the last reported EPS and 30% of the median of three. The adaptive model mixes this with the last EPS using their recent absolute errors. Only earlier published filings qualify. Fourth fiscal quarters are generally absent. Thermal data remain a separate research test.",
  ],
  [
    "Oil storage",
    "Cushing crude stocks",
    "Weekly change · million barrels",
    ["No change", "Four-week drift", "Storage ridge", "Clipped ridge"],
    2,
    "EIA",
    "Each Friday, report Cushing and US non-SPR ending stocks in thousands of barrels. Use 315 or more consecutive Fridays.",
    "The next weekly change uses local and national inventories, recent flows and seasonal terms. Ridge regression fits the last 260 eligible weeks. Clipped ridge adds a half-year cycle and limits extreme training changes to the 5th and 95th percentiles. The reporting lag reduces the time between the release and the next observation. A shadow measurement alone cannot establish inventory. The 90% range uses the last 104 weekly absolute errors.",
  ],
  [
    "Stock ranges",
    "Monthly return range",
    "Adjusted return · %",
    ["Gaussian", "Adaptive", "Blended range", "Zero drift", "Midpoint", "50/50 range"],
    2,
    "Adjusted closes",
    "Monthly adjusted return and annualized daily volatility in percent, for 7–40 stocks across 27–240 identical months. Both equity tabs share this file.",
    "The Gaussian range uses 24 months of log returns. The adaptive model applies prior pooled quantiles to a volatility estimate from the last month and six months. The blend combines their endpoints 35/65. Zero drift removes estimated trend from the Gaussian part. Midpoint averages that blend with the zero-drift Gaussian. The 50/50 range averages adaptive and zero-drift Gaussian endpoints. Score equals width plus 20 times any distance beyond the interval. Lower is better.",
  ],
  [
    "Allocation",
    "Portfolio allocation",
    "Growth of 100 after costs",
    ["Equal weight", "30% cap", "15% cap"],
    1,
    "Adjusted closes",
    "Use the same monthly file as Stock ranges. Each company needs a row in every month. Costs apply to both purchases and sales.",
    "The optimizer minimizes portfolio variance using 24 trailing months and 20% diagonal shrinkage, without shorting. Recent weights uses a 30% cap and halves observation weights every 12 months. Gradual moves 75% toward the latest target after entry, so drift can exceed the target cap. Costs include initial purchases and trades from drifted holdings. Positions exclude cash. One basis point is 0.01%. Risk and realized growth measure different objectives.",
  ],
  [
    "Bitcoin",
    "Bitcoin volatility",
    "Annualized volatility · %",
    ["Prior day", "Log HAR", "HAR + DVOL", "Weekend HAR", "Split weekend"],
    3,
    "Deribit",
    "Daily realized BTC volatility and closing DVOL in annualized percentage points. Supply 397 or more consecutive UTC days.",
    "The model fits 365 prior examples of daily log volatility, using one-day, seven-day and thirty-day history. The third model includes the last available closing options index. Weekend HAR adds a Saturday or Sunday flag for the forecast date in UTC. Split weekend estimates each weekend day separately. The 90% range uses 180 prior absolute log errors. This estimates volatility, not direction.",
  ],
];
const sources = seed.slice(),
  memo = new Map();
let section = 0,
  engine,
  seq = [],
  past = [],
  revealed = false;
const methods = () =>
  section === 3
    ? [...cfg[3][3], ...(engine.sectors ? ["Sector limits"] : []), "Recent weights", "Gradual"]
    : cfg[section][3];
const inputName = () =>
  sources[sourceId()] === seed[4]
    ? "five sectors"
    : sources[sourceId()] === seed[sourceId()]
      ? "bundled"
      : "local";
const sourceId = () => [0, 1, 2, 2, 3][section];
function download(file, txt, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([txt], { type }));
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
function prepare(k, file) {
  const rows = parse(file, k, new Date().toISOString().slice(0, 10));
  let obj = {};
  if (k === 0) {
    obj.names = [...new Set(rows.map((r) => r[1]))].sort();
    ensure(obj.names.length <= 100, "Limit imports to 100 issuers.");
    obj.byName = Object.fromEntries(
      obj.names.map((name) => [name, earnings(rows, name)]),
    );
    ensure(
      Object.values(obj.byName).every((a) => a.length >= 2),
      "Need eight or more reports per issuer.",
    );
  } else if (k === 2) {
    obj = matrix(rows);
    obj.bands = ranges(obj);
    obj.plans = portfolio(obj, 10);
    obj.fee = 10;
  } else {
    obj.series = risk(rows, k === 1);
    ensure(
      obj.series.length >= 2,
      "Insufficient history. Check the minimum sample size.",
    );
  }
  JSON.stringify(obj, (key, v) => {
    ensure(
      typeof v !== "number" || Number.isFinite(v),
      "Values outside numeric range.",
    );
    return v;
  });
  return obj;
}
function activate(idx, replace = false) {
  const id = [0, 1, 2, 2, 3][idx],
    prior = $("#ticker").value;
  if (!memo.has(id)) memo.set(id, prepare(id, sources[id]));
  engine = memo.get(id);
  section = idx;
  const [label, title, plot, models, defaultModel, src, format, explain] =
    cfg[idx];
  document
    .querySelectorAll("nav button")
    .forEach((b, j) => b.setAttribute("aria-pressed", j === idx));
  const active = $("nav [aria-pressed=true]");
  $("nav").scrollLeft = active.offsetLeft - $("nav").offsetLeft - 12;
  $("h1").textContent = title;
  $("#plotLabel").textContent = plot;
  $("#sectors").hidden = id !== 2;
  $("#format").textContent =
    format +
    (id === 2
      ? " Load 40 stocks to try five sectors, or add a sector column to the example. Use one fixed label per company. This replaces both equity views."
      : "");
  $("#explain").textContent =
    explain +
    (section === 3 && engine.sectors
      ? " Sector limits split capital equally across sectors. Each stock receives 50% to 150% of its sector’s equal share based on inverse volatility. A single-stock sector gets its full budget."
      : "");
  $("#source").textContent =
    (inputName() === "five sectors"
      ? "Five sectors"
      : sources[id] === seed[id]
        ? src
        : "Local CSV") +
    "   /   " +
    String(idx + 1).padStart(2, "0");
  $("#method").replaceChildren(...methods().map((m) => new Option(m)));
  $("#method").selectedIndex = idx === 3 && engine.sectors ? 3 : defaultModel;
  $("#company").hidden = ![0, 2].includes(idx);
  $("#friction").hidden = $("#holdings").hidden = idx !== 3;
  $("#ticker").replaceChildren(
    ...(engine.names || []).map((n) => new Option(n)),
  );
  if (engine.names?.includes(prior)) $("#ticker").value = prior;
  if (idx === 3) $("#fee").value = String(engine.fee);
  $("#status").textContent = replace
    ? "Dataset updated. Forecasts recalculated."
    : "";
  $(".key").innerHTML =
    idx === 3
      ? "<span>Selected</span><span>Equal weight</span>"
      : `<span>Observed</span><span>${idx === 2 ? "90% range" : "Forecast"}</span>`;
  update(true);
}
function update(reset) {
  const ticker = $("#ticker").value,
    idx = engine.names?.indexOf(ticker);
  if (section === 0) seq = engine.byName[ticker];
  else if (section === 2)
    seq = engine.bands.map((r) => ({
      ...r,
      p: r.p[idx],
      y: r.y?.[idx] ?? null,
    }));
  else if (section === 3) seq = engine.plans;
  else seq = engine.series;
  const end = seq.length - 1;
  $("#time").max = end;
  if (reset) $("#time").value = end;
  show();
}
const value = (v) =>
  section === 0 ? dollar(v) : section === 1 ? fmt(v, 3) : pct(v);
const table = (head, rows, selected = -1) =>
  "<thead><tr>" +
  head.map((x) => "<th>" + x + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r, i) =>
        '<tr class="' +
        (i === selected ? "pick" : "") +
        '">' +
        r.map((x) => "<td>" + x + "</td>").join("") +
        "</tr>",
    )
    .join("") +
  "</tbody>";
function draw() {
  const svg = $("#plot"),
    w = svg.clientWidth,
    h = svg.clientHeight,
    j = $("#method").selectedIndex;
  if (!w) return;
  const shown = past.slice(-72),
    low = 52,
    right = w - 6,
    bottom = h - 24;
  const arrays =
    section === 3
      ? [j, 0].map((k) => {
          let wealth = 100;
          return [
            100,
            ...past.map((r) => (wealth *= 1 + r.net[k] / 100)),
          ].slice(-73);
        })
      : [
          shown.map((r) => r.y),
          ...(section === 2
            ? [0, 1].map((k) => shown.map((r) => r.p[j][k]))
            : [shown.map((r) => r.p[j])]),
        ];
  if (!shown.length) {
    svg.innerHTML = '<text x="5" y="55">No earlier scores yet</text>';
    return;
  }
  const lo = Math.min(...arrays.flat()),
    hi = Math.max(...arrays.flat()),
    pad = (hi - lo) * 0.07 || 1;
  const x = (k) =>
      low + ((right - low) * k) / Math.max(1, arrays[0].length - 1),
    y = (v) => bottom - ((bottom - 9) * (v - lo + pad)) / (hi - lo + pad * 2);
  const points = (a) => a.map((v, k) => x(k) + "," + y(v));
  let text = "";
  for (let i = 0; i <= 4; i++) {
    const v = lo + ((hi - lo || 0) * i) / 4;
    if (i && lo === hi) break;
    text +=
      '<path stroke="#d8dfdc" d="M' +
      low +
      " " +
      y(v) +
      "H" +
      right +
      '"/><text x="44" text-anchor="end" y="' +
      (y(v) + 4) +
      '">' +
      fmt(v, hi > 100 ? 0 : 1) +
      "</text>";
  }
  if (section === 2)
    text +=
      '<polygon fill="#efe0ce" opacity=".6" points="' +
      points(arrays[1]).concat(points(arrays[2]).reverse()).join(" ") +
      '"/>';
  for (let i = arrays.length - 1; i >= 0; i--) {
    const a = arrays[i],
      stroke = i ? "#b35632" : "#007163";
    text +=
      '<polyline fill="none" stroke-linejoin="round" stroke-width="' +
      (i ? 1.5 : 2) +
      '" stroke="' +
      stroke +
      '" points="' +
      points(a).join(" ") +
      '"/><circle cx="' +
      x(a.length - 1) +
      '" cy="' +
      y(a.at(-1)) +
      '" r="3" fill="' +
      stroke +
      '"/>';
  }
  text +=
    '<text x="' +
    low +
    '" y="' +
    (h - 3) +
    '">' +
    shown[0].date +
    '</text><text x="' +
    right +
    '" text-anchor="end" y="' +
    (h - 3) +
    '">' +
    shown.at(-1).date +
    "</text>";
  svg.innerHTML = text;
}
function show() {
  const t = at(),
    a = seq[t],
    j = $("#method").selectedIndex,
    port = section === 3,
    band = section === 2,
    end = t === seq.length - 1;
  past = seq.slice(0, t).filter((r) => section !== 0 || r.filed <= a.cut);
  const names = methods(),
    headline = $("#headline"),
    stat = [],
    pred = a.p?.[j];
  $("#cursor").textContent = a.date;
  $("#time").setAttribute("aria-valuetext", a.date);
  $("#prev").disabled = t === 0;
  $("#next").disabled = end;
  $("#target").textContent =
    (end ? "File estimate" : "Historical replay") + " / " + a.date;
  $("#about").textContent =
    (section === 0 || band ? $("#ticker").value + " · " : "") +
    "Inputs through " +
    a.cut +
    (end ? " · Check the file date before use" : "");
  $("#basis").textContent =
    names[j] +
    (section === 1
      ? " · Change " + value(pred) + " million barrels"
      : section === 0
        ? " · Diluted EPS"
        : band
          ? " · Central 90% interval"
          : port
            ? " · " + engine.fee + " bps per dollar traded"
            : " · Annualized risk");
  let rows, headers;
  if (port) {
    const w = a.w[j],
      pairs = engine.names.map((s, k) => [s, w[k]]).sort((a, b) => b[1] - a[1]);
    headline.textContent =
      pct(pairs.slice(0, 5).reduce((v, x) => v + 100 * x[1], 0)) +
      " in top five";
    stat.push(
      ["Effective holdings", fmt(1 / dot(w, w), 1)],
      ["Turnover", pct(a.turnover[j] * 100)],
      ["Estimated cost", fmt(a.turnover[j] * engine.fee, 1) + " bps"],
    );
    $("#sectorTotals").hidden = !engine.sectors;
    if (engine.sectors) {
      $("#sectorTotals").innerHTML = table(
        ["Sector", ...names],
        [...new Set(engine.sectors)]
          .sort()
          .map((g) => [
            g,
            ...a.w.map((v) =>
              pct(100 * sum(v.filter((_, i) => engine.sectors[i] === g))),
            ),
          ]),
      );
    }
    $("#weights").innerHTML = table(
      ["Company", ...(engine.sectors ? ["Sector"] : []), ...names],
      pairs.map(([s]) => [
        s,
        ...(engine.sectors ? [engine.sectors[engine.names.indexOf(s)]] : []),
        ...a.w.map((weights) => pct(100 * weights[engine.names.indexOf(s)])),
      ]),
    );
    headers = ["Model", "Ann. risk", "Net change", "Worst month"];
    rows = names.map((n, k) => {
      const v = past.map((r) => r.net[k]);
      return [
        n,
        v.length > 1 ? pct(sd(v) * Math.sqrt(12)) : "–",
        v.length
          ? pct(100 * (v.reduce((a, b) => a * (1 + b / 100), 1) - 1))
          : "–",
        v.length ? pct(Math.min(...v)) : "–",
      ];
    });
  } else {
    headline.textContent = band
      ? pred.map(pct).join(" to ")
      : section === 1
        ? fmt(a.level + pred, 3) + "M bbl"
        : value(pred);
    headers = band
      ? ["Model", "Score", "Coverage", "Mean width"]
      : ["Model", "Mean error¹", "Median error¹", "Worst error¹"];
    rows = names.map((n, k) => {
      let v = past.map((r) => loss(r.y, r.p[k]));
      if (!v.length) return [n, "–", "–", "–"];
      return band
        ? [
            n,
            fmt(avg(v)),
            pct(
              100 *
                avg(past.map((r) => +(r.p[k][0] <= r.y && r.y <= r.p[k][1]))),
            ),
            pct(avg(past.map((r) => r.p[k][1] - r.p[k][0]))),
          ]
        : [n, ...[avg(v), quant(v, 0.5), Math.max(...v)].map(value)];
    });
    if (band)
      stat.push(
        ["Range width", pct(pred[1] - pred[0])],
        ["Prior coverage", rows[j][2]],
      );
    else
      stat.push(
        [
          section === 1 ? "Previous change" : "Previous observation",
          past.length ? value(past.at(-1).y) : "–",
        ],
        ["Mean absolute error", rows[j][1]],
      );
    if (a.bands) {
      const settled = past.filter((r) => r.bands);
      const inside = settled.filter(
        (r) => r.bands[j][0] <= r.y && r.y <= r.bands[j][1],
      ).length;
      stat.unshift([
        section === 1 ? "90% change range" : "90% risk range",
        a.bands[j].map(value).join(" to "),
      ]);
      if (settled.length)
        stat.push([
          "Prior coverage (" + settled.length + ")",
          pct((100 * inside) / settled.length),
        ]);
    }
    stat.push(["Earlier forecasts", String(past.length)]);
  }
  $("#numbers").innerHTML = stat
    .map(
      ([k, v]) =>
        '<div class="stat"><span>' +
        k +
        "</span><strong>" +
        v +
        "</strong></div>",
    )
    .join("");
  $("#scores").innerHTML = table(headers, rows, j);
  $("#sampleInfo").textContent =
    (past.length
      ? past[0].date +
        " through " +
        past.at(-1).date +
        " · " +
        past.length +
        " periods"
      : "No settled observations") +
    (band
      ? " · Lower interval scores are better."
      : port
        ? " · After costs, using drifted weights."
        : " · ¹ Absolute errors, lower is better.");
  const outcome = $("#outcome");
  outcome.replaceChildren();
  revealed = false;
  if (end) outcome.textContent = "No outcome in this file.";
  else {
    const btn = document.createElement("button");
    btn.textContent = "Reveal outcome";
    btn.onclick = () => {
      revealed = true;
      outcome.textContent = port
        ? "Net return " + pct(a.net[j])
        : band
          ? "Actual " +
            pct(a.y) +
            (pred[0] <= a.y && a.y <= pred[1]
              ? " · Inside range"
              : " · Outside range")
          : (section === 1 ? "Actual change " : "Actual ") +
            value(a.y) +
            " · Error " +
            value(loss(a.y, pred));
    };
    outcome.append(btn);
  }
  draw();
}
cfg.forEach(([n], i) => {
  const b = document.createElement("button");
  b.textContent = n;
  b.onclick = () => {
    if (location.hash === "#" + deskLinks[i]) activate(i);
    else location.hash = deskLinks[i];
  };
  $("nav").append(b);
});
$("#time").oninput = show;
$("#prev").onclick = () => {
  $("#time").stepDown();
  show();
};
$("#next").onclick = () => {
  $("#time").stepUp();
  show();
};
$("#resetTime").onclick = () => update(true);
$("#method").onchange = show;
$("#ticker").onchange = () => update(section === 0);
$("#fee").onchange = () => {
  engine.fee = +$("#fee").value;
  engine.plans = portfolio(engine, engine.fee, engine.plans);
  update(false);
};
$("#load").onclick = () => {
  $("#sources").hidden = !$("#sources").hidden;
  $("#load").setAttribute("aria-expanded", !$("#sources").hidden);
};
$("#sectors").onclick = () => {
  const parsed = prepare(2, seed[4]);
  memo.set(2, parsed);
  sources[2] = seed[4];
  activate(section, true);
};
$("#sample").onclick = () =>
  download(
    ["filings", "cushing", "stocks", "bitcoin"][sourceId()] + ".csv",
    inputName() === "five sectors" ? seed[4] : seed[sourceId()],
    "text/csv",
  );
$("#open").onclick = () => $("#upload").click();
$("#upload").onchange = async (e) => {
  const f = e.target.files[0],
    id = sourceId();
  if (!f) return;
  try {
    ensure(f.size <= 2000000, "Choose a file under 2 MB.");
    let raw = await f.text();
    const parsed = prepare(id, raw);
    ensure(id === sourceId(), "Return to the original study and retry.");
    memo.set(id, parsed);
    sources[id] = raw;
    activate(section, true);
  } catch (err) {
    $("#status").textContent = "Original data kept. " + err.message;
  } finally {
    e.target.value = "";
  }
};
$("#reset").onclick = () => {
  sources[sourceId()] = seed[sourceId()];
  memo.delete(sourceId());
  activate(section, true);
};
$("#save").onclick = () => {
  const { y, net, filed, ...point } = seq[at()];
  const payload = {
    project: cfg[section][0],
    models: methods(),
    sectors: section === 3 ? engine.sectors : undefined,
    input: inputName(),
    ticker: [0, 2].includes(section) ? $("#ticker").value : undefined,
    symbols: section === 3 ? engine.names : undefined,
    cost_bps: section === 3 ? engine.fee : undefined,
    selected: $("#method").value,
    point,
    observed: revealed ? (net ?? y) : undefined,
  };
  download(
    "estimate-" + section + "-" + point.cut + ".json",
    JSON.stringify(payload, null, 2),
    "application/json",
  );
};
window.addEventListener("resize", draw);
const deskLinks = ["factory", "oil", "paths", "clusters", "btc"];
function openDesk() {
  activate(Math.max(0, deskLinks.indexOf(location.hash.slice(1))));
}
window.addEventListener("hashchange", openDesk);
openDesk();
