// Pure time-ordered forecast functions. Units are listed in DESK.md.
const sum = (a) => a.reduce((x, y) => x + y, 0),
  avg = (a) => sum(a) / a.length;
function dot(a, b) {
  let v = 0;
  for (let j = 0; j < a.length; j++) v += a[j] * b[j];
  return v;
}
const sd = (a, dd = 1) => {
  let m = avg(a);
  return Math.sqrt(sum(a.map((v) => (v - m) ** 2)) / (a.length - dd));
};
const cols = (a) => a[0].map((_, i) => a.map((r) => r[i]));
const clip = (x, l, h) => Math.max(l, Math.min(h, x));
function quant(a, p) {
  const b = a.slice().sort((u, v) => u - v),
    i = p * (b.length - 1),
    j = Math.floor(i);
  return b[j] + (b[Math.ceil(i)] - b[j]) * (i - j);
}
function ensure(ok, msg) {
  if (!ok) throw Error(msg);
}
function number(s) {
  ensure(
    typeof s === "string" &&
      /^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?$/i.test(s) &&
      Math.abs(+s) < 1e10,
    "Expected a finite number.",
  );
  return +s;
}
function day(s) {
  ensure(
    /^\d{4}-\d\d-\d\d$/.test(s) &&
      Number.isFinite(Date.parse(s)) &&
      new Date(s).toISOString().slice(0, 10) === s,
    "Invalid date.",
  );
  return s;
}
function add(s, n) {
  return new Date(Date.parse(s) + 86400000 * n).toISOString().slice(0, 10);
}
function month(s, n) {
  let d = new Date(day(s + "-01"));
  d.setUTCMonth(d.getUTCMonth() + n);
  return d.toISOString().slice(0, 7);
}
const headers = [
  "end,symbol,filed,eps,accession",
  "date,cushing_kb,us_kb",
  "month,symbol,return_pct,vol_pct",
  "date,rv,dvol",
];
function parse(text, k, today) {
  const lines = text.trim().split(/\r?\n/);
  const header = lines.shift(),
    grouped = k === 2 && header === headers[2] + ",sector";
  ensure(
    grouped || header === headers[k],
    "Use the exact columns in the sample file.",
  );
  ensure(
    lines.length > 0 && lines.length <= 15000,
    "Supply 1 to 15,000 observations.",
  );
  let data = [],
    seen = new Set();
  for (const line of lines) {
    let fields = line.split(",").map((s) => s.trim());
    ensure(
      fields.length === header.split(",").length,
      "Check the column count.",
    );
    let [d, n, x, y, acc] = fields;
    let id = k === 0 || k === 2 ? n : "";
    if (id || k === 0 || k === 2)
      ensure(
        /^[A-Z][A-Z0-9.-]{0,11}$/.test(n),
        "Use an uppercase stock symbol.",
      );
    ensure(!seen.has(d + "|" + id), "Duplicate date for " + id);
    seen.add(d + "|" + id);
    if (k === 2) {
      ensure(
        month(d, 0) < today.slice(0, 7) && number(x) > -100 && number(y) > 0,
        "Use closed months with valid returns and positive volatility.",
      );
      if (grouped)
        ensure(
          /^[A-Za-z][A-Za-z0-9 &.-]{0,31}$/.test(acc),
          "Check sector labels.",
        );
      data.push(grouped ? [d, n, +x, +y, acc] : [d, n, +x, +y]);
      continue;
    }
    ensure(day(d) < today, "Use completed dates only.");
    if (k === 0) {
      ensure(
        day(x) > d && x <= today && /^[0-9-]+$/.test(acc),
        "Check SEC filing date or accession.",
      );
      data.push([d, n, x, number(y), acc]);
    } else {
      ensure(
        number(n) > 0 &&
          number(x) > 0 &&
          (k !== 1 || (+x > +n && new Date(d).getUTCDay() === 5)),
        "Check prices, volatility or Friday inventories.",
      );
      data.push([d, +n, +x]);
    }
  }
  data.sort((a, b) => a[0].localeCompare(b[0]));
  if (k === 1 || k === 3)
    for (let j = 1; j < data.length; j++)
      ensure(
        add(data[j - 1][0], k === 1 ? 7 : 1) === data[j][0],
        "Missing period before " + data[j][0],
      );
  return data;
}
// Ridge regression on lagged, standardized features with unpenalized intercept.
function ridge(X, Y, now, penalty) {
  const matrix = cols(X),
    means = matrix.map(avg),
    scale = matrix.map((c) => sd(c, 0) || 1),
    m = avg(Y);
  const z = matrix.map((c, j) => c.map((v) => (v - means[j]) / scale[j]));
  const A = z.map((c, j) => [
    ...z.map((b, i) => dot(c, b) + (j === i ? penalty : 0)),
    dot(
      c,
      Y.map((v) => v - m),
    ),
  ]);
  for (let j = 0; j < A.length; j++) {
    let p = A[j][j];
    A[j] = A[j].map((x) => x / p);
    for (let i = 0; i < A.length; i++)
      if (i !== j) {
        const v = A[i][j];
        A[i] = A[i].map((x, k) => x - v * A[j][k]);
      }
  }
  return m + sum(A.map((r, j) => (r.at(-1) * (now[j] - means[j])) / scale[j]));
}
function earnings(rows, name) {
  const r = rows.filter((v) => v[1] === name),
    out = [];
  for (let t = 6; t <= r.length; t++) {
    const old = r.slice(0, t).filter((v) => !r[t] || v[2] < r[t][0]);
    if (old.length < 6) continue;
    const a = old.map((v) => v[3]),
      l = a.at(-1),
      median = quant(a.slice(-3), 0.5);
    const blend = 0.7 * l + 0.3 * median;
    // Weight the last filing and the median according to their prior absolute errors.
    const loss = out.filter((v) => !r[t] || v.filed < r[t][0]).slice(-12);
    const e = loss.map((v) => Math.abs(v.p[0] - v.y)),
      b = loss.map((v) => Math.abs(v.p[1] - v.y));
    const w = (sum(b) + 0.5) / (sum(e) + sum(b) + 1);
    out.push({
      cut: old
        .map((v) => v[2])
        .sort()
        .at(-1),
      date: r[t]?.[0] || "Next report",
      filed: r[t]?.[2],
      y: r[t]?.[3] ?? null,
      p: [l, blend, w * l + (1 - w) * blend],
    });
  }
  return out;
}
function risk(rows, oil) {
  const days = d => {
    const day = new Date(d+"T00:00:00Z").getUTCDay();
    return [Number(day===6),Number(day===0)];
  };
  const semiannual = t => [Math.cos(t*4*Math.PI/52.18),Math.sin(t*4*Math.PI/52.18)];
  const weekend = (d) => Number([0,6].includes(new Date(d+"T00:00:00Z").getUTCDay()));
  const history = [],
    out = [],
    lag = oil ? 53 : 30,
    win = oil ? 260 : 365;
  const a = rows.map((r) => (oil ? r[1] / 1000 : Math.log(r[1]))),
    b = rows.map((r, i) => (oil ? r[2] / 1000 - a[i] : Math.log(r[2])));
  for (let t = lag; t <= a.length; t++) {
    const last = a[t - 1],
      drift = (last - a[t - 5]) / 4;
    const x = oil
      ? [
          last - a[t - 2],
          drift,
          last - a[t - 14],
          last - a[t - 53],
          last,
          avg(b.slice(t - 4, t)) - avg(b.slice(t - 8, t - 4)),
          b[t - 1] - b[t - 2],
          Math.cos((t * 2 * Math.PI) / 52.18),
          Math.sin((t * 2 * Math.PI) / 52.18),
        ]
      : [last, avg(a.slice(t - 7, t)), avg(a.slice(t - 30, t)), b[t - 1]];
    const y = rows[t] ? (oil ? a[t] - last : a[t]) : null;
    if (history.length >= win) {
      const h = history.slice(-win),
        X = h.map((r) => r.x),
        Y = h.map((r) => r.y);
      const f = ridge(X, Y, x, oil ? 40 : 10);
      const p = oil
        ? [0, drift, f]
        : [
            Math.exp(last),
            Math.exp(
              ridge(
                X.map((r) => r.slice(0, 3)),
                Y,
                x.slice(0, 3),
                10,
              ),
            ),
            Math.exp(f),
            Math.exp(ridge(
              h.map((r) => [...r.x, r.weekend]),
              Y, [...x, weekend(add(rows[t-1][0], 1))], 10
            )),
          ];
      if (oil) {
        const lower = quant(Y, .05), upper = quant(Y, .95);
        p.push(ridge(h.map(r=>[...r.x,...r.extra]), Y.map(v=>clip(v,lower,upper)),
          [...x,...semiannual(t)],40));
      } else {
        p.push(Math.exp(ridge(h.map(r=>[...r.x,...r.extra]), Y,
          [...x,...days(add(rows[t-1][0],1))],10)));
      }
      // Only settled forecast errors enter the rolling interval.
      const span = oil ? 104 : 180;
      const bands =
        out.length < span
          ? null
          : p.map((pred, j) => {
              const errors = out
                .slice(-span)
                .map((r) =>
                  oil
                    ? Math.abs(r.y - r.p[j])
                    : Math.abs(Math.log(r.y) - Math.log(r.p[j])),
                )
                .sort((a, b) => a - b);
              const radius = errors[Math.ceil(0.9 * (span + 1)) - 1];
              return oil
                ? [pred - radius, pred + radius]
                : [pred * Math.exp(-radius), pred * Math.exp(radius)];
            });
      out.push({
        bands,
        cut: rows[t - 1][0],
        date: add(rows[t - 1][0], oil ? 7 : 1),
        y: y === null ? null : oil ? y : rows[t][1],
        p,
        level: oil ? last : null,
      });
    }
    history.push({ x, y, extra: oil ? semiannual(t) : days(add(rows[t-1][0],1)), weekend: oil ? 0 : weekend(add(rows[t-1][0], 1)) });
  }
  return out;
}
function matrix(rows) {
  const names = [...new Set(rows.map((r) => r[1]))].sort(),
    dates = [...new Set(rows.map((r) => r[0]))],
    R = [],
    V = [];
  ensure(
    names.length >= 7 &&
      names.length <= 40 &&
      dates.length >= 27 &&
      dates.length <= 240,
    "Use 7 to 40 stocks and 27 to 240 months.",
  );
  const lookup = new Map(rows.map((r) => [r[0] + ":" + r[1], r]));
  dates.forEach((d, t) => {
    if (t) ensure(month(dates[t - 1], 1) === d, "Missing month before " + d);
    const g = names.map((n) => lookup.get(d + ":" + n));
    ensure(g.every(Boolean), "Missing a company in " + d);
    R.push(g.map((r) => r[2] / 100));
    V.push(g.map((r) => r[3] / 100));
  });
  let sectors;
  if (rows[0].length === 5) {
    const mapping = new Map(rows.map((r) => [r[1], r[4]]));
    ensure(
      rows.every((r) => mapping.get(r[1]) === r[4]),
      "Sector changed for a company.",
    );
    sectors = names.map((n) => mapping.get(n));
    ensure(new Set(sectors).size >= 2, "Supply two or more sectors.");
  }
  return { names, dates, R, V, sectors };
}
function ranges(panel) {
  const { names, dates, R, V } = panel,
    L = R.map((row) => row.map(Math.log1p)),
    past = [],
    out = [];
  for (let t = 6; t <= R.length; t++) {
    const scale = cols(V.slice(t - 6, t)).map(
      (a) =>
        Math.exp(0.5 * (Math.log(a.at(-1)) + avg(a.map(Math.log)))) /
        Math.sqrt(12),
    );
    if (t >= 24) {
      const q = [quant(past, 0.05), quant(past, 0.95)];
      const values = cols(L.slice(t - 24, t)).map((a, j) => {
        const h = sd(a) * 1.644853627,
          u = avg(a);
        const gaussian = [u - h, u + h].map((v) => 100 * Math.expm1(v));
        const centered = [-h,h].map((v) => 100 * Math.expm1(v));
        const adaptive = q.map((v) => 100 * Math.expm1(scale[j] * v));
        return [
          gaussian,
          adaptive,
          adaptive.map((v, k) => 0.65 * v + 0.35 * gaussian[k]),
          adaptive.map((v, k) => 0.65 * v + 0.35 * centered[k]),
          adaptive.map((v, k) => 0.325 * v + 0.675 * centered[k]),
          adaptive.map((v,k) => .5*(v+centered[k])),
        ];
      });
      out.push({
        cut: dates[t - 1],
        date: month(dates[t - 1], 1),
        p: values,
        y: R[t]?.map((v) => 100 * v) ?? null,
      });
    }
    if (L[t]) past.push(...L[t].map((x, j) => x / scale[j]));
  }
  return out;
}
function project(v, cap) {
  let lo = Math.min(...v) - cap,
    hi = Math.max(...v);
  for (let j = 0; j < 50; j++) {
    const mid = (lo + hi) / 2;
    let size = 0;
    for (let i = 0; i < v.length; i++) size += clip(v[i] - mid, 0, cap);
    if (size > 1) lo = mid;
    else hi = mid;
  }
  return v.map((x) => clip(x - hi, 0, cap));
}
function minRisk(r, cap, recent = false) {
  const weights = r.map((_,i) => 2 ** ((i + 1 - r.length) / 12));
  const z = cols(r).map((c) => {
    if (!recent) return c.map((x) => x - avg(c));
    const m = dot(c, weights) / sum(weights);
    return c.map((x,i) => (x-m)*Math.sqrt(weights[i]));
  });
  const cov = z.map((c, j) => z.map((b, k) => dot(c, b) * (j === k ? 1 : 0.8)));
  const bound = Math.max(...cov.map((a) => sum(a.map(Math.abs))));
  ensure(bound > 0, "Zero covariance in training window.");
  // Diagonal shrinkage supplies a lower eigenvalue bound for acceleration.
  const floor = 0.2 * Math.min(...cov.map((row, i) => row[i]));
  const beta =
    (Math.sqrt(bound) - Math.sqrt(floor)) /
    (Math.sqrt(bound) + Math.sqrt(floor));
  const step = (x) =>
    project(
      x.map((v, i) => v - dot(cov[i], x) / bound),
      cap,
    );
  let w = z.map(() => 1 / z.length),
    y = w;
  for (let j = 0; j < 5000; j++) {
    const next = step(y);
    const momentum = w.length >= 30 || j >= 2999 ? beta : 0;
    const tol = momentum ? 1e-10 : 1e-8;
    if (
      next.every((x, i) => Math.abs(x - w[i]) < tol) &&
      (!momentum || step(next).every((x, i) => Math.abs(x - next[i]) < tol))
    )
      return next;
    y = next.map((x, i) => x + momentum * (x - w[i]));
    w = next;
  }
  throw Error("Allocation failed to converge.");
}
function balance(train, sectors) {
  const vol = cols(train).map((x) => sd(x));
  ensure(
    vol.every((v) => v > 1e-12),
    "Sector model needs nonconstant returns.",
  );
  const groups = new Set(sectors),
    result = vol.map(() => 0);
  for (const group of groups) {
    const ix = sectors.flatMap((g, i) => (g === group ? [i] : []));
    const inverse = ix.map((i) => 1 / vol[i]),
      mean = avg(inverse);
    const tilt = inverse.map((v) => v / mean - 1);
    const bound = Math.max(1, 2 * Math.max(...tilt.map(Math.abs)));
    ix.forEach((i, j) => {
      result[i] = (1 + tilt[j] / bound) / ix.length / groups.size;
    });
  }
  return result;
}
function portfolio(panel, fee = 10, existing = null) {
  const { names, dates, R } = panel,
    out = [];
  let previous = Array.from({ length: panel.sectors ? 6 : 5 }, () =>
    names.map(() => 0),
  );
  for (let t = 24; t <= R.length; t++) {
    const train = R.slice(t - 24, t);
    const w = existing
      ? existing[t - 24].w
      : [
          names.map(() => 1 / names.length),
          minRisk(train, 0.3),
          minRisk(train, 0.15),
        ];
    if (!existing && panel.sectors) w.push(balance(train, panel.sectors));
    if (!existing) {
      w.push(minRisk(train, 0.3, true));
      w.push(w[1].map((x,i) => t===24 ? x : .75*x+.25*previous.at(-1)[i]));
    }
    const turnover = w.map((v, j) =>
      sum(v.map((x, k) => Math.abs(x - previous[j][k]))),
    );
    const gross = w.map((v) => 1 + (R[t] ? dot(v, R[t]) : 0));
    const net = R[t]
      ? gross.map((x, j) => 100 * (x * (1 - (turnover[j] * fee) / 10000) - 1))
      : null;
    out.push({
      date: month(dates[t - 1], 1),
      cut: dates[t - 1],
      w,
      turnover,
      net,
    });
    if (R[t])
      previous = w.map((v, j) =>
        v.map((x, k) => (x * (1 + R[t][k])) / gross[j]),
      );
  }
  return out;
}
function loss(y, p) {
  return Array.isArray(p)
    ? p[1] - p[0] + 20 * Math.max(0, p[0] - y, y - p[1])
    : Math.abs(y - p);
}
if (typeof module !== "undefined")
  module.exports = {
    parse,
    earnings,
    risk,
    matrix,
    ranges,
    portfolio,
    loss,
    sd,
    avg,
    headers,
  };
