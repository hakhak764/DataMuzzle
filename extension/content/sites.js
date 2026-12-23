// SPDX-License-Identifier: MIT
// One entry per chat site. To add a site: add its entry here, add its address to "matches" in manifest.json (twice), run
// `npm test` in extension-tools. Nothing else.
//
//   name    shown to the user
//   hosts   exact host names (never a wildcard)
//   path    optional: only pages under this path
//   box     CSS for the message box. Optional: without it, or when it stops matching after a redesign, the largest visible
//           multi-line text box on the page is used (see findBox in editor.js)
//   send    CSS for the send button. Optional: buttons are also recognised by their form, name and test id
//   reply   CSS for one answer. Optional: used to show a whole answer with the real values
//
// Chosen from Similarweb's worldwide list of most visited AI chat sites (November 2026), without the role-play sites; Hugging
// Chat was added because people who care about open models use it.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};

const SITES = [
  { name: "ChatGPT", hosts: ["chatgpt.com"], box: "#prompt-textarea", send: "[data-testid=send-button], #composer-submit-button",
    reply: "[data-message-author-role=assistant], [data-turn=assistant]" },
  { name: "Gemini", hosts: ["gemini.google.com"], box: "rich-textarea [contenteditable=true]", send: ".send-button, [data-test-id=send-button-container] button",
    reply: "model-response, message-content" },
  { name: "Claude", hosts: ["claude.ai"], box: "[data-testid=chat-input], div.ProseMirror[contenteditable=true]", send: "[data-testid=chat-input-send], button[aria-label='Send message']",
    reply: "[role=article], .font-claude-response" },
  { name: "DeepSeek", hosts: ["chat.deepseek.com"], box: "textarea", reply: ".ds-markdown" },
  { name: "Grok", hosts: ["grok.com"], box: "form [contenteditable=true], form textarea", send: "form button[type=submit]", reply: "[data-testid=assistant-message]" },
  { name: "Copilot", hosts: ["copilot.microsoft.com", "copilot.com", "www.copilot.com", "copilot.cloud.microsoft", "m365.cloud.microsoft"],
    box: "#userInput, #m365-chat-editor-target-element", send: "[data-testid=submit-button]", reply: "[data-content=ai-message]" },
  { name: "Perplexity", hosts: ["www.perplexity.ai"], box: "#ask-input", send: "[data-testid=submit-button], button[aria-label=Submit]", reply: "[id^=markdown-content]" },
  { name: "Muse", hosts: ["muse.ai", "www.muse.ai"] },
  { name: "Meta AI", hosts: ["www.meta.ai"], reply: "[data-message-type=assistant]" },
  { name: "Qwen", hosts: ["chat.qwen.ai"], box: "#chat-input, .message-input-textarea", send: ".chat-prompt-send-button, .send-button", reply: ".qwen-chat-message" },
  { name: "Duck.ai", hosts: ["duck.ai"], reply: "[data-testid=assistant-message]" },
  { name: "Kimi", hosts: ["www.kimi.com"], box: "[data-lexical-editor][role=textbox], .chat-input-editor", send: ".send-button, .send-button-container", reply: ".segment-assistant, .segment-container" },
  { name: "Le Chat", hosts: ["chat.mistral.ai"], send: "form button[type=submit]", reply: "[data-message-author-role=assistant]" },
  { name: "Poe", hosts: ["poe.com"], box: "textarea[class*=GrowingTextArea]", send: "[data-button-send=true]", reply: "[class^=Message_selectableText]" },
  { name: "HuggingChat", hosts: ["huggingface.co"], path: "/chat", box: "form textarea", send: "form button[type=submit]", reply: "[data-message-role=assistant]" },
];

DM.sites = {
  SITES,
  find: (host, path = "/") => SITES.find((s) => s.hosts.includes(host) && (!s.path || path === s.path || path.startsWith(`${s.path}/`))) ?? null,
};
})();
