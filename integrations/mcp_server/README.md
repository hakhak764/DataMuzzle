# DataMuzzle MCP server

<!-- mcp-name: io.github.hakhak764/datamuzzle -->

Lets any MCP app (Claude Desktop, Claude Code, Cursor and others) scan and mask **local files** before a model reads them:
API keys, passwords, names, phones, national IDs, IBANs, cards and emails. Built for Arabic, French and English data and for the
formats of the Maghreb, Egypt, the Levant and the Gulf. Plain Python, no model download, no network.

```bash
claude mcp add datamuzzle -- uvx --from git+https://github.com/hakhak764/DataMuzzle datamuzzle-mcp --allow-dir .
```

- **It does not protect automatically.** The model has already read what you type in the chat. Name the file, do not paste it.
- **No tool returns a real value.** The values can only be written back into a new local file, after you confirm.
- **It misses some values, names above all.** Read a masked copy before you share it.

Install for other apps, settings, design, limits and comparison:
[docs/MCP.md](https://github.com/hakhak764/DataMuzzle/blob/main/docs/MCP.md)

Licence: this folder is MIT; the detector inside the package is AGPL-3.0, with its rule packs under MIT.
