// SPDX-License-Identifier: MIT
// The extension's worker. Four small jobs: the toolbar badge, the first page after installing, keeping the current placeholders in
// chrome.storage.session, which is memory (never written to disk) and closed to web pages and page scripts, and, in Firefox,
// connecting the panel to the guard on its page.
"use strict";
const LIMIT = 20000;   // placeholders kept per site; the oldest go first

const BADGE = { on: ["", "#0b7f7c"], busy: [null, "#0b7f7c"], off: ["off", "#5b6770"], none: ["", "#5b6770"], blind: ["!", "#b3261e"] };

/** Which site is asking? Taken from the browser's own record of the sender, never from the message. */
function siteOf(sender) {
  if (sender.id !== chrome.runtime.id || !sender.tab || sender.frameId !== 0) return null;
  try { return new URL(sender.url).host; } catch { return null; }
}

let queue = Promise.resolve();   // one change at a time, so two tabs can't overwrite each other
const change = (key, fn) => (queue = queue.then(async () => {
  const old = (await chrome.storage.session.get(key))[key] ?? [];
  await chrome.storage.session.set({ [key]: fn(old) });
}).catch(() => {}));

chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (sender.id !== chrome.runtime.id || !msg || typeof msg !== "object") return;
  if (msg.type === "forget" && !sender.tab) { forget().then(() => reply(true)); return true; }   // from the settings page
  if (msg.type === "forget" && sender.url?.startsWith(chrome.runtime.getURL("ui/options.html"))) { forget().then(() => reply(true)); return true; }
  if (msg.type === "options" && isPanel(sender)) return void chrome.runtime.openOptionsPage();
  const site = siteOf(sender);
  if (!site) return;
  const key = `vault:${site}`;
  if (msg.type === "vault:load") { queue.then(() => chrome.storage.session.get([key, `meter:${site}`])).then((r) => reply({ entries: r[key] ?? [], meter: r[`meter:${site}`] ?? [] }), () => reply(null)); return true; }
  if (msg.type === "meter" && Array.isArray(msg.left)) return void change(`meter:${site}`, (old) => {   // two tabs: the one that has spent more counts
    const kept = new Map(old.map((e) => [e[0], e])), left = ([kind, n, at]) => n - (at / 1000) * (kind === "words" ? 10 : 1);   // see Meter
    for (const e of msg.left.slice(0, 40)) if (Array.isArray(e) && typeof e[0] === "string" && Number.isFinite(e[1]) && Number.isFinite(e[2]) && !(kept.has(e[0]) && left(kept.get(e[0])) < left(e))) kept.set(e[0], e);
    return [...kept.values()];
  });
  if (msg.type === "vault:add" && Array.isArray(msg.entries)) {
    const good = msg.entries.filter((e) => Array.isArray(e) && (e.length === 3 || e.length === 4) && e.every((x) => typeof x === "string" && x.length < 5000));
    change(key, (old) => [...old, ...good].slice(-LIMIT));
  } else if (msg.type === "state" && Object.hasOwn(BADGE, msg.state)) {
    const [text, color] = BADGE[msg.state], tabId = sender.tab.id;
    chrome.action.setBadgeText({ tabId, text: text ?? (msg.n ? String(Math.min(99, Number(msg.n) || 0)) : "") }).catch(() => {});
    chrome.action.setBadgeBackgroundColor({ tabId, color }).catch(() => {});
  }
});

/** Our own panel, in a frame on a page. The guard still asks it for its ticket. */
const isPanel = (sender) => sender?.id === chrome.runtime.id && sender.tab && sender.frameId > 0 && !!sender.url?.startsWith(chrome.runtime.getURL("ui/panel.html"));
chrome.runtime.onConnect.addListener((panel) => {
  if (!isPanel(panel.sender) || !panel.name.startsWith("frame:")) return panel.disconnect();
  const guard = chrome.tabs.connect(panel.sender.tab.id, { name: panel.name, frameId: 0 });
  for (const [from, to] of [[panel, guard], [guard, panel]]) {
    from.onMessage.addListener((m) => { try { to.postMessage(m); } catch { /* the other side is gone */ } });
    from.onDisconnect.addListener(() => { void chrome.runtime.lastError; to.disconnect(); });
  }
});

async function forget() {
  await queue;
  await chrome.storage.session.clear();
  for (const tab of await chrome.tabs.query({})) chrome.tabs.sendMessage(tab.id, { type: "forget" }).catch(() => {});
}

chrome.runtime.onInstalled.addListener(({ reason }) => {
  if (reason === "install") chrome.tabs.create({ url: chrome.runtime.getURL("ui/welcome.html") });
});
