// Score the address file (addressfile/find_address.ts) against Geosupport, row by row, on the
// same test rows batch.py sent to Geosupport:
//   node tests/referee.ts [~/.cache/betanyc/address/nyc-addresses.sqlite]
// Reads data/in.csv and data/out_ll.csv (tests/to_lonlat.py makes it from out.csv). Only rows as written
// ("address" and "corner"): the file does its own cleanup (readings() in find_address.ts).
import { readFileSync } from "node:fs";
import { AddressFile, feet } from "../addressfile/find_address.ts";

const f = new AddressFile(process.argv[2] ?? `${process.env.HOME}/.cache/betanyc/address/nyc-addresses.sqlite`);
const csv = (p: string) => {
  const [h, ...rows] = readFileSync(p, "utf8").trim().split("\n").map(parse);
  return rows.map((r) => Object.fromEntries(h.map((k, i) => [k, r[i] ?? ""])));
};
function parse(line: string): string[] { // ponytail: enough CSV for batch.py's own files (quotes, no newlines in fields)
  const out: string[] = []; let cur = "", q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true; else if (c === ",") { out.push(cur); cur = ""; } else cur += c;
  }
  out.push(cur); return out;
}

const geo = new Map<string, any>();
for (const o of csv("data/out_ll.csv")) if (o.ok === "1" && o.lat && !geo.has(`${o.id}|${o.kind}`)) geo.set(`${o.id}|${o.kind}`, o);

const own = new Map(csv("data/points.csv").filter((p) => Math.abs(+p.lat) > 1).map((p) => [p.id, { lat: +p.lat, lon: +p.lon }]));
const S = new Map<string, { n: number; geo: number; file: number; both: number; one: number; agree: number; fileOnly: number; checked: number; near: number }>();
for (const r of csv("data/in.csv")) {
  if (r.kind !== "address" && r.kind !== "corner") continue;
  if (r.source === "liquor license" && r.kind === "corner") continue; // batch.py's guesses, not real corners
  const text = r.kind === "corner" ? `${r.a} & ${r.b}` : r.zip ? `${r.a}, ${r.zip}` : r.a;
  const mine = f.find(text, Number(r.boro) || undefined).found;
  const g = geo.get(`${r.id}|${r.kind}`);
  const key = `${r.source} | ${r.kind}`;
  const s = S.get(key) ?? { n: 0, geo: 0, file: 0, both: 0, one: 0, agree: 0, fileOnly: 0, checked: 0, near: 0 };
  s.n++; s.geo += +!!g; s.file += +!!mine.length;
  if (g && mine.length) {
    s.both++; s.one += +(mine.length === 1);
    const gp = { lat: +g.lat, lon: +g.lon };
    s.agree += +(r.kind === "address" && g.bbl ? mine.some((m) => String(m.bbl) === g.bbl) : mine.some((m) => feet(m, gp) < 300));
  }
  if (!g && mine.length) {
    s.fileOnly++;
    const p = own.get(r.id);
    if (p) { s.checked++; s.near += +mine.some((m) => feet(m, p) < 1000); }
  }
  S.set(key, s);
}
const pct = (a: number, b: number) => (b ? ((100 * a) / b).toFixed(1) + "%" : "–");
console.log("| Source | Kind | Rows | Geosupport placed | Address file placed | Agree, when both placed | …file gave one answer (else it asks which) | File placed, Geosupport did not | …of those, within 1,000 ft of the record's own point |");
console.log("|---|---|---|---|---|---|---|---|---|");
for (const [k, s] of [...S].sort()) {
  const [src, kind] = k.split(" | ");
  console.log(`| ${src} | ${kind} | ${s.n.toLocaleString()} | ${pct(s.geo, s.n)} | ${pct(s.file, s.n)} | ${pct(s.agree, s.both)} | ${pct(s.one, s.both)} | ${s.fileOnly} | ${pct(s.near, s.checked)} of ${s.checked} |`);
}
