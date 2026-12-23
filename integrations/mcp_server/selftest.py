"""datamuzzle-mcp --self-test: start the real server, talk to it as an MCP client would, and check the answers.

All values are invented. Works in a temporary folder, uses no network and needs no AI account.
"""
import sys
import tempfile
from pathlib import Path

import anyio
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.types import ElicitResult

VALUES = ["Mehdi Trabelsi", "08452196", "98 452 117", "TN59 1000 6035 1835 9847 8831", "سامي الجريدي", "22 145 789",
          "sk_live_51HxYzAbCdEfGhIjKlMnOp"]
SAMPLE = ("Client: Mehdi Trabelsi, CIN 08452196, tél 98 452 117, IBAN TN59 1000 6035 1835 9847 8831\n"
          "العميل سامي الجريدي، هاتفه 22 145 789\n"
          "STRIPE_KEY=sk_live_51HxYzAbCdEfGhIjKlMnOp\n")


def server(folder: str, *flags: str) -> StdioServerParameters:
    package = (__package__ or "").rsplit(".", 1)
    root = Path(__file__).resolve().parents[len(package)]   # what must be importable: site-packages, or the repository
    code = f"import sys; sys.path.insert(0, {str(root)!r}); from {__package__}.server import main; main()"
    return StdioServerParameters(command=sys.executable, args=["-P", "-c", code, "--allow-dir", folder, *flags])


async def check() -> list[tuple[str, bool]]:
    asked = []

    async def approve(_context, params) -> ElicitResult:
        asked.append(params.message)
        return ElicitResult(action="accept", content={"approve": True})

    done = []
    with tempfile.TemporaryDirectory() as folder:
        original = Path(folder, "clients.txt")
        original.write_bytes(SAMPLE.encode())   # bytes: write_text would change the line ends on Windows
        async with Client(server(folder), elicitation_callback=approve) as client:
            async def call(tool: str, **arguments):
                r = await client.call_tool(f"datamuzzle_{tool}", arguments)
                return r.structured_content, "".join(getattr(c, "text", "") for c in r.content), r.is_error

            page, raw, _ = await call("read_file_masked", path="clients.txt")
            masked = page["masked_text"]
            print("\nWhat the AI model receives:\n\n" + masked)
            done.append((f"all {len(VALUES)} sample values are hidden", not any(v in raw for v in VALUES)))
            copy, _, _ = await call("mask_file", path="clients.txt")
            saved = Path(folder, copy["saved_as"]).read_bytes().decode()
            done.append((f"masked copy saved as {copy['saved_as']}, original unchanged",
                         saved == masked and original.read_bytes().decode() == SAMPLE))
            _, message, refused = await call("scan_file", path="../outside.txt")
            done.append(("a file outside the allowed folder is refused", refused and "outside the folders" in message))
            restored, raw, _ = await call("restore_to_file", text=masked, file_name="reply")
            back = Path(folder, restored["saved_as"]).read_bytes().decode()
            done.append(("real values come back in a local file only, after a confirmation",
                         len(asked) == 1 and back == SAMPLE and not any(v in raw + asked[0] for v in VALUES)))
    return done


def run() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Windows: output sent to a file is not UTF-8 by default
    results = anyio.run(check)
    for label, ok in results:
        print(f"{'OK  ' if ok else 'FAIL'} {label}")
    good = all(ok for _, ok in results)
    print("\nDataMuzzle MCP server works on this machine." if good else "\nSomething is wrong: please open an issue on GitHub.")
    return 0 if good else 1
