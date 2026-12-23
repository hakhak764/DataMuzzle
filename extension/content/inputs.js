// SPDX-License-Identifier: MIT
// The only file that runs among the page's own scripts. It holds no value and knows no secret.
//
// Many sites open the file window from an <input type="file"> they never put on the page. The events of such an input reach
// nobody but the site, so the guard could not check the file. Here it is placed on the page, out of sight, before it opens.
"use strict";
(() => {
const { apply } = Reflect;
function place(input) {
  if (input.type !== "file" || input.isConnected || !document.documentElement) return;
  const before = input.getAttribute("style");
  input.style.display = "none";
  document.documentElement.append(input);
  const leave = () => {
    if (input.parentNode === document.documentElement) input.remove();
    before === null ? input.removeAttribute("style") : input.setAttribute("style", before);
  };
  input.addEventListener("change", leave, { once: true });
  input.addEventListener("cancel", leave, { once: true });
}
const proto = HTMLInputElement.prototype;
for (const name of ["click", "showPicker"]) {
  const original = proto[name];
  if (typeof original !== "function") continue;
  Object.defineProperty(proto, name, { configurable: true, enumerable: true, writable: true, value: { [name]() {
    try { place(this); } catch { /* the site's own window opens all the same */ }
    return apply(original, this, arguments);
  } }[name] });
}
})();
