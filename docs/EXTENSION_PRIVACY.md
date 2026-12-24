# Privacy policy: DataMuzzle browser extension

Last changed: 23 December 2026. Applies to version 0.1.

**The extension collects nothing and sends nothing.** It has no server, no account, no analytics and no advertising. It never
opens a network connection; its own security policy forbids it (`connect-src 'none'`), and a test in the repository fails if
that changes.

## What it reads

On the AI chat sites listed below, and nowhere else, it reads:

- the text in the message box, to find private values in it;
- text, Excel, Word and PDF files you choose to upload, to tell you if they hold private values;
- the site's answers, to find DataMuzzle's own placeholders in them.

All of this happens inside your browser, on your device.

## What it keeps, and where

| what | where | how long |
|---|---|---|
| Which placeholder stands for which real value | in memory (`chrome.storage.session`), never on disk | until you close the browser, or press "Forget all real values now" in the settings |
| A file you choose, while it is checked | in memory | until you have answered |
| How many words and values were compared with that list lately: numbers only, a limit against sites that guess | in memory, never on disk | the same |
| Your settings: what to hide, sites switched off, language | in this browser, on this device | until you remove the extension |
| The words you ask it to always hide, if you add any | in this browser, on this device, not encrypted | until you delete them |

Nothing is synchronised to other devices and nobody else, including the makers of DataMuzzle, can see any of it.

## What the chat site sees

DataMuzzle replaces private values when you paste or send. The site receives your message with the placeholders. While you
type, the site's own page can already read its own message box; DataMuzzle can't prevent that. Values the rules miss, and
values you choose to show, reach the site like any other text. What the site does with your messages is covered by its own
privacy policy.

## Permissions

- **Storage:** for the settings and the in-memory list above.
- **Access to the listed sites:** to read and change the message box there. The list is in
  [`extension/manifest.json`](../extension/manifest.json); there is no access to any other site.

## Changes and questions

Changes to this policy are commits to this file, so its full history is public. Questions: open an issue on
[GitHub](https://github.com/hakhak764/DataMuzzle/issues). Never put real personal data in an issue.
