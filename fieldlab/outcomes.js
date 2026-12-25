// Local-only scoring for the fixed 2026-12-25 forecast batch.
(() => {
  const keys = ["factory", "oil", "paths", "clusters", "btc"];
  const base = keys.map((k) => data[k].settlement);
  const panel = $("#outcomes"),
    picker = $("#files"),
    note = $("#message");
  const issuers = {
    1675149: "AA",
    1018963: "ATI",
    949157: "CENX",
    17843: "CRS",
    811596: "KALU",
    861884: "RS",
    108516: "WOR",
  };
  function iso(d) {
    if (
      typeof d !== "string" ||
      !/^\d{4}-\d\d-\d\d$/.test(d) ||
      !Number.isFinite(Date.parse(d)) ||
      new Date(d).toISOString().slice(0, 10) !== d
    )
      throw Error("Invalid calendar date.");
    return d;
  }
  function number(s) {
    if (
      typeof s !== "number" &&
      (typeof s !== "string" ||
        !/^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$/.test(s))
    )
      throw Error("Expected a numeric value.");
    const n = Number(s);
    if (!Number.isFinite(n) || Math.abs(n) > 1e12)
      throw Error("Value out of range.");
    return n;
  }
  function eps(body, today) {
    const f = JSON.parse(body),
      name = issuers[Number(f.cik)];
    const rows =
      f.facts?.["us-gaap"]?.EarningsPerShareDiluted?.units?.["USD/shares"];
    if (!name || !Array.isArray(rows))
      throw Error("Expected SEC Company Facts for an issuer in the forecast.");
    const hits = rows
      .filter((r) => {
        if (
          r.form !== "10-Q" ||
          iso(r.end) < "2026-12-25" ||
          iso(r.filed) > today
        )
          return false;
        const length =
          (Date.parse(r.end) - Date.parse(iso(r.start))) / 86400000;
        const delay = (Date.parse(r.filed) - Date.parse(r.end)) / 86400000;
        return length >= 80 && length <= 100 && delay > 0 && delay <= 90;
      })
      .sort(
        (a, b) => a.end.localeCompare(b.end) || a.filed.localeCompare(b.filed),
      );
    if (!hits.length) return [];
    const r = hits[0];
    if (
      hits.some(
        (other) =>
          other.end === r.end && other.filed === r.filed && other.val !== r.val,
      )
    )
      throw Error("Conflicting EPS disclosures.");
    return [
      [
        0,
        name,
        {
          actual: number(r.val),
          period: r.end,
          filed: r.filed,
          accession: String(r.accn),
        },
      ],
    ];
  }
  function prices(file, body, today) {
    const lines = body.trim().split(/\r?\n/),
      fields = lines
        .shift()
        .split(",")
        .map((x) => x.trim());
    const fred =
      fields[0] === "observation_date" &&
      fields.length === 2 &&
      ["DCOILBRENTEU", "CBBTCUSD"].includes(fields[1]);
    const di = fred ? 0 : fields.indexOf("timestamp"),
      pi = fred ? 1 : fields.indexOf("adjusted_close");
    if (di < 0 || pi < 0 || new Set(fields).size !== fields.length)
      throw Error(
        "Expected FRED prices or daily adjusted closes. Forecast exports cannot be used as prices.",
      );
    const ticker = file.name.replace(/\.csv$/i, "").toUpperCase();
    const targets = [2, 3].filter((i) =>
      Object.hasOwn(data[keys[i]].batch?.values || {}, ticker),
    );
    if (!fred && !targets.length)
      throw Error("Use the ticker as filename, such as AMD.csv.");
    const px = new Map();
    for (const line of lines) {
      if (!line.trim()) continue;
      const cells = line.split(",").map((x) => x.trim());
      if (cells.length !== fields.length)
        throw Error("Inconsistent CSV columns.");
      const d = iso(cells[di]);
      if (d > today || (fred && cells[pi] === "")) continue;
      const val = number(cells[pi]);
      if (
        val <= 0 ||
        px.has(d) ||
        (!fred && [0, 6].includes(new Date(d).getUTCDay()))
      )
        throw Error("Invalid price, duplicate date or weekend equity close.");
      px.set(d, val);
    }
    if (!fred) {
      if (
        today <= "2027-01-29" ||
        !px.has("2026-12-31") ||
        !px.has("2027-01-29")
      )
        return [];
      const value = number(
        100 * (px.get("2027-01-29") / px.get("2026-12-31") - 1),
      );
      return targets.map((i) => [i, ticker, { actual: value }]);
    }
    const btc = fields[1] === "CBBTCUSD";
    const needed = btc
      ? [
          "2026-12-27",
          "2026-12-28",
          "2026-12-29",
          "2026-12-30",
          "2026-12-31",
          "2027-01-01",
          "2027-01-02",
          "2027-01-03",
        ]
      : ["2026-12-24", "2026-12-29", "2026-12-30", "2026-12-31"];
    if (today <= "2027-01-03" || !needed.every((d) => px.has(d))) return [];
    const days = [...px.keys()].filter((d) => d <= "2027-01-03").sort();
    const closes = days
      .slice(days.findIndex((d) => d >= "2026-12-28") - 1)
      .map((d) => px.get(d));
    const squared = closes
      .slice(1)
      .map((v, j) => (Math.log(v) - Math.log(closes[j])) ** 2);
    const actual =
      100 *
      Math.sqrt(
        ((btc ? 365 : 252) * squared.reduce((x, y) => x + y, 0)) /
          squared.length,
      );
    return [[btc ? 4 : 1, btc ? "BTC" : "Brent", { actual }]];
  }
  function compute(i, observed, today) {
    const values = data[keys[i]].batch.values;
    const entries = Object.entries(observed);
    const result = {
      observed,
      pending: Object.keys(values).length - entries.length,
      as_of: today,
      source: "Local files",
    };
    if (i === 3) {
      if (!result.pending)
        result.net_return = [0, 1, 2].map(
          (j) =>
            (100 +
              entries.reduce((s, [k, a]) => s + values[k][j] * a.actual, 0)) *
              0.999 -
            100,
        );
      return result;
    }
    for (const [k, item] of entries) {
      const a = item.actual;
      if (i === 2) item.covered = values[k].map(([l, h]) => l <= a && a <= h);
      item.loss = values[k].map((v) =>
        i === 2
          ? v[1] - v[0] + 20 * Math.max(0, v[0] - a, a - v[1])
          : Math.abs(v - a),
      );
    }
    result.mean_loss = [0, 1, 2].map(
      (j) =>
        entries.reduce((s, [, item]) => s + item.loss[j], 0) / entries.length,
    );
    return result;
  }
  function render() {
    const study = data[keys[active]];
    forecast(active, study);
    $("#live").open = true;
    $("#counts").textContent = keys
      .map((k, i) => {
        const d = data[k];
        return d.batch
          ? tabs[i] +
              " " +
              Object.keys(d.settlement?.observed || {}).length +
              "/" +
              Object.keys(d.batch.values).length
          : "";
      })
      .filter(Boolean)
      .join(" · ");
  }
  const reset = $("#resetScores");
  reset.onclick = () => {
    keys.forEach((k, i) => (data[k].settlement = base[i]));
    render();
    note.textContent = "Original report restored.";
  };
  picker.onchange = async () => {
    const files = Array.from(picker.files);
    if (!files.length) return;
    picker.disabled = reset.disabled = true;
    const today = new Date().toISOString().slice(0, 10);
    const pending = new Map();
    let accepted = 0;
    try {
      if (files.length > 40 || files.some((f) => f.size > 16000000))
        throw Error("Choose up to 40 files, each at most 16 MB.");
      for (const file of files) {
        const body = (await file.text()).trimStart();
        const rows = body.startsWith("{")
          ? eps(body, today)
          : prices(file, body, today);
        if (rows.length) accepted++;
        for (const [i, k, v] of rows) {
          const study = data[keys[i]];
          if (!study.batch)
            throw Error(
              "This report has custom inputs for the selected study.",
            );
          if (!pending.has(i))
            pending.set(i, structuredClone(study.settlement?.observed || {}));
          const obs = pending.get(i);
          if (obs[k] && obs[k].actual !== v.actual)
            throw Error(
              "Conflicting observations. Restore the original report before replacing local values.",
            );
          obs[k] = v;
        }
      }
      const next = Array.from(pending, ([i, values]) => [
        i,
        compute(i, values, today),
      ]);
      for (const [i, score] of next) data[keys[i]].settlement = score;
      render();
      note.textContent =
        accepted +
        " of " +
        files.length +
        " files matched complete outcomes. " +
        (accepted < files.length
          ? "Incomplete or future periods stay pending."
          : "Results are local and unverified.");
    } catch (err) {
      note.textContent =
        "No changes. " +
        (err instanceof SyntaxError ? "Invalid JSON." : err.message);
    } finally {
      picker.disabled = reset.disabled = false;
      picker.value = "";
    }
  };
  panel.hidden = !keys.some((k) => data[k].batch);
})();
