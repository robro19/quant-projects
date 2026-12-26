// Primary windows fixed before calculating the comparisons.
const fs = require("node:fs"),
  d = require("./desk.js");
const load = (name, k) =>
  d.parse(
    fs.readFileSync(__dirname + "/data/desk/" + name + ".csv", "utf8"),
    k,
    "2026-12-25",
  );
const f = load("firms", 0),
  s = d.matrix(load("stocks", 2));
const eps = [...new Set(f.map((r) => r[1]))]
  .flatMap((n) =>
    d
      .earnings(f, n)
      .filter((r) => r.y !== null && r.date >= "2020")
      .map((r) => [r.date, n, r.y, ...r.p]),
  )
  .sort((a, b) => a[0].localeCompare(b[0]));
const bands = d
  .ranges(s)
  .filter((r) => r.y)
  .flatMap((r) =>
    s.names.map((name, j) => [r.date, name, r.y[j], ...r.p[j].slice(0,3).flat()]),
  );
const port = d
  .portfolio(s)
  .filter((r) => r.net)
  .map((r) => [r.date, "", 0, ...r.net.slice(0,3)]);
process.stdout.write(
  JSON.stringify({ factory: eps, paths: bands, clusters: port }),
);
