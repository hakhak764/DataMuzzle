import fs from "node:fs";
// How the extension does on the labelled sets in bench/, with its default settings (bare cities stay visible).
// Run: node extension-tools/measure.mjs   These sets were written by this project, so the numbers are optimistic.
const R = new URL("../", import.meta.url).pathname;
for (const f of ["detector/runtime.js","detector/detector.js","detector/table-rules.js","detector/tables.js","core/placeholder.js","core/named.js", "core/people.js", "core/reading.js","core/plan.js"]) await import(R+"extension/"+f);
const { plan:{detect, untitled} } = globalThis.DataMuzzle;
const TAG=/\[([A-Z_]+):([^\]]*)\]/g;
let tot={};
for (const f of ["arabic_pii_v1","arabic_pii_v2_heldout","arabic_pii_v3_heldout","names_unlisted_v2","names_unlisted_v3","tn_heldout_v4","tn_ids_v1","intl_ids_v1","pt_br_pii_v1"]) {
  const r={struct:[0,0],name:[0,0],addr:[0,0],clean:[0,0]};
  for (const line of fs.readFileSync(R+`bench/${f}.txt`,"utf8").split("\n")) {
    if (!line.trim()||line.startsWith("#")) continue;
    let text="",last=0; const gold=[];
    for (const m of line.matchAll(TAG)) { text+=line.slice(last,m.index); gold.push([m[1],text.length,text.length+m[2].length]); text+=m[2]; last=m.index+m[0].length; }
    text+=line.slice(last);
    const got=detect(text);
    if (!gold.length) { r.clean[1]++; if (got.length) r.clean[0]++; continue; }
    for (const [t,s0,e] of gold) { const s = DataMuzzle.reading.unlabelled(untitled({ type: t, value: text.slice(s0, e), start: s0 })).start;   // "Mr" and "CIN" may stay visible
      const k=t==="PER"?"name":t==="LOC"?"addr":"struct"; r[k][1]++; let c=0; for (let i=s;i<e;i++) if (got.some(g=>g.start<=i&&i<g.end)) c++; if (c>=(e-s)*0.99) r[k][0]++; }
  }
  console.log(f.padEnd(24), "numbers/emails/secrets", r.struct.join("/"), " names", r.name.join("/"), " places", r.addr.join("/"), " clean flagged", r.clean.join("/"));
  for (const k in r) { tot[k]??=[0,0]; tot[k][0]+=r[k][0]; tot[k][1]+=r[k][1]; }
}
console.log(tot);
