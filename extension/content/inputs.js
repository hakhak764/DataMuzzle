// SPDX-License-Identifier: MIT
// The only file that runs among the page's own scripts. It holds no value and knows no secret.
//
// Many sites open the file window from an <input type="file"> they never put on the page, or take off it at once. The events of
// such an input reach nobody but the site, so the guard could not check the file. Here it is placed on the page, out of sight,
// for as long as the file window is open.
"use strict";
(() => {
const { apply } = Reflect;
const open = new WeakSet();
function follow(input) {
  if (!(input instanceof HTMLInputElement) || input.type !== "file" || open.has(input)) return;
  open.add(input);
  const style = input.getAttribute("style");
  let placed = false;
  const place = () => {
    if (input.isConnected || !document.documentElement) return;
    placed = true;
    input.style.display = "none";
    document.documentElement.append(input);
  };
  const watch = new MutationObserver(place);
  const leave = () => {
    watch.disconnect();
    open.delete(input);
    if (!placed) return;
    if (input.parentNode === document.documentElement) input.remove();
    style === null ? input.removeAttribute("style") : input.setAttribute("style", style);
  };
  place();
  watch.observe(document, { childList: true, subtree: true });
  input.addEventListener("change", leave, { once: true });
  input.addEventListener("cancel", leave, { once: true });
}
/** Before the browser's own `name` runs on an element, look at the input it opens. */
function before(proto, name, inputOf) {
  const original = proto[name];
  if (typeof original !== "function") return;
  Object.defineProperty(proto, name, { configurable: true, enumerable: true, writable: true, value: { [name]() {
    try { follow(inputOf(this, arguments[0])); } catch { /* the site's own window opens all the same */ }
    return apply(original, this, arguments);
  } }[name] });
}
before(HTMLInputElement.prototype, "click", (el) => el);
before(HTMLInputElement.prototype, "showPicker", (el) => el);
before(HTMLInputElement.prototype, "dispatchEvent", (el, event) => (event?.type === "click" ? el : null));
before(HTMLLabelElement.prototype, "click", (el) => el.control);
})();
