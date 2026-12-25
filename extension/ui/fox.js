// SPDX-License-Identifier: MIT
// The DataMuzzle fox as inline SVG, built node by node (no innerHTML). The padlock on its muzzle is the status light:
//   shut  = protected     open = not protected
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const NS = "http://www.w3.org/2000/svg";
const el = (tag, attrs, ...kids) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids);
  return n;
};
// the padlock body, 10 x 6 pixels, same colours as the logo: k ink, n navy, b blue, t teal, m mint, . empty
const BODY = [".kkkkkkkk.", "kkkkkkkkkk", "kkkkkknbbb", "kkkkntttt t".replace(" ", ""), "kkkbtttttm", "kknttttmmk", ".ntttmmmm."];
const INK = { k: "var(--fox-ink, #0b1020)", n: "#0b3a7a", b: "#0b5a86", t: "#12a39f", m: "#12e8b0" };

DM.fox = (size = 20) => {
  const px = [];
  BODY.forEach((row, y) => {
    for (let x = 0; x < row.length; ) {   // one rectangle per run of the same colour
      let w = 1;
      while (row[x + w] === row[x]) w++;
      if (row[x] !== ".") px.push(el("rect", { x: 11 + x, y: 21 + y, width: w + 0.02, height: 1.02, fill: INK[row[x]] }));
      x += w;
    }
  });
  const shackle = el("path", { d: "M13 21v-3h1v-1h1v-1h2v1h1v1h1v3h-1v-3h-1v-1h-2v1h-1v3z", transform: "translate(0 0)", fill: INK.k, class: "fox-shackle" });
  return el("svg", { viewBox: "4 1 24 28", width: size, height: size, "aria-hidden": "true", class: "fox" },
    el("path", { d: "M7 3l7 5.6L7 14z", fill: "#12a39f" }), el("path", { d: "M7 7.4l4.1 3.3L7 14z", fill: INK.k }),
    el("path", { d: "M25 3l-7 5.6L25 14z", fill: "#12a39f" }), el("path", { d: "M25 7.4l-4.1 3.3L25 14z", fill: INK.k }),
    el("circle", { cx: 11.6, cy: 15, r: 0.9, fill: INK.k }), el("circle", { cx: 20.4, cy: 15, r: 0.9, fill: INK.k }),
    shackle, el("g", { class: "fox-lock" }, ...px));
};
})();
