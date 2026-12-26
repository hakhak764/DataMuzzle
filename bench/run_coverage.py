"""What stays visible: one row per Arab country, one column per kind of sensitive data.

    python bench/run_coverage.py bench/arab_coverage/dev.jsonl -v                # the gateway's detector, and what it missed
    python bench/run_coverage.py bench/arab_coverage/test.jsonl --layer mcp      # as the MCP server uses it: tables too
    python bench/run_coverage.py bench/tables/test.jsonl --layer plugin          # as the Claude Code and OpenCode plugins use it, profile "dev"
    python bench/run_coverage.py bench/arab_coverage/test.jsonl --markdown       # the tables of docs/27

A value counts as hidden only when every letter and digit of it is inside something the detector found. "Half of a phone
number was masked" is a miss here. The kind the detector gives is not compared: a tax number hidden as an account is hidden.
Other personal values of the same line count too, under their own kind. "Harmless text hidden" keeps the score honest: a rule that
masks the whole line would hide everything.

Lines: JSON with "country" (ISO code, XX for none), "kind", "lang", "shape" and "text", values tagged as [KIND:value]. A file with "text"
and "spans" works too, such as the evaluation set of Bayanat Labs (CC BY 4.0, github.com/Bayanat-Labs/arabic-pii-pack): it was written by
other people, so it is the fairer judge.
"""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "integrations" / "mcp_server"), str(Path(__file__).resolve().parent)]
from metrics import parse  # noqa: E402

COUNTRIES = {"DZ": "Algeria", "BH": "Bahrain", "KM": "Comoros", "DJ": "Djibouti", "EG": "Egypt", "IQ": "Iraq", "JO": "Jordan", "KW": "Kuwait",
             "LB": "Lebanon", "LY": "Libya", "MR": "Mauritania", "MA": "Morocco", "OM": "Oman", "PS": "Palestine", "QA": "Qatar", "SA": "Saudi Arabia",
             "SO": "Somalia", "SD": "Sudan", "SY": "Syria", "TN": "Tunisia", "AE": "UAE", "YE": "Yemen", "FR": "France"}
BY_COUNTRY = {"PER": "names", "LOC": "places, addresses", "PHONE": "phones", "NATID": "national ID", "RESID": "residence", "PASSPORT": "passport", "DOB": "birth date",
              "LICENCE": "driving licence", "PLATE": "plates", "TAXID": "tax", "COMPANYID": "company", "SOCIALID": "social security", "IBAN": "IBAN", "ACCOUNT": "bank account"}
EVERYWHERE = {"EMAIL": "e-mail", "CARD": "payment card", "SECRET": "password, key", "HEALTHID": "medical file", "STAFFID": "employee number",
              "SALARY": "salary", "HEALTH": "illness"}


# The names of other sets for the same kinds. A URL is no personal value here, so it is not counted.
_ALSO = {"PERSON": "PER", "PHONE_NUMBER": "PHONE", "IBAN_CODE": "IBAN", "EMAIL_ADDRESS": "EMAIL", "SA_NATIONAL_ID": "NATID", "SA_IQAMA": "RESID", "EG_NATIONAL_ID": "NATID",
         "KW_CIVIL_ID": "NATID", "AE_EMIRATES_ID": "NATID", "BH_CPR": "NATID", "SA_VEHICLE_PLATE": "PLATE", "AE_VEHICLE_PLATE": "PLATE", "URL": None}


def load(path: str) -> list[dict]:
    """Each line gets "plain" and "gold": the text without tags, and (kind, start, end) of its values."""
    lines = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    lines = [line for line in lines if not line.get("spans") or any(_ALSO.get(x["entity_type"], "?") for x in line["spans"])]
    for line in lines:
        if "spans" in line:
            line["plain"], line["gold"] = line["text"], [(k, x["start"], x["end"]) for x in line["spans"] if (k := _ALSO.get(x["entity_type"], x["entity_type"]))]
            line |= {"country": "XX", "lang": line.get("variety", ""), "shape": line.get("digit_script", "")}
        else:
            line["plain"], line["gold"] = parse(line["text"])
    return lines


def _find(args: tuple[str, str]) -> list[tuple[str, int, int]]:
    text, layer = args
    if layer == "mcp":
        from worker import check
        return [tuple(x) for x in check(text, "full", [], [])]
    if layer == "plugin":
        from integrations.agent_core import find
        return [(e.type, e.start, e.end) for e in find(text, "dev")]
    from gateway.pii import detect
    return [(e.type, e.start, e.end) for e in detect(text) if e.type != "UNVERIFIED"]


def state(text: str, s: int, e: int, spans: list[tuple[str, int, int]]) -> str:
    """hidden, partly or visible"""
    chars = [i for i in range(s, e) if text[i].isalnum()] or list(range(s, e))   # "!!??" can be a password
    inside = sum(any(a <= i < b for _, a, b in spans) for i in chars)
    return "hidden" if inside == len(chars) else "partly" if inside else "visible"


def score(lines: list[dict], layer: str) -> dict:
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(_find, [(line["plain"], layer) for line in lines], chunksize=20))
    r = {"country": defaultdict(lambda: [0, 0]), "shape": defaultdict(lambda: [0, 0]), "lang": defaultdict(lambda: [0, 0]), "clean": [0, 0], "missed": [], "alarms": [],
         "partly": 0, "beside": [0, 0]}
    for line, spans in zip(lines, found):
        text, gold = line["plain"], line["gold"]
        if not gold:
            r["clean"][1] += 1
            r["clean"][0] += bool(spans)
            if spans:
                r["alarms"].append((line["id"], text, [(k, text[a:b]) for k, a, b in spans]))
            continue
        inside = {i for _, s, e in gold for i in range(s, e)}
        beside = [any(a <= i < b for _, a, b in spans) for i, c in enumerate(text) if i not in inside and c.isalnum()]
        r["beside"][0] += sum(beside)
        r["beside"][1] += len(beside)
        for kind, s, e in gold:
            got = state(text, s, e, spans)
            r["partly"] += got == "partly"
            for table, key in (("country", (line["country"], kind)), ("shape", (line["shape"], kind)), ("lang", (line["lang"], kind))):
                r[table][key][0] += got == "hidden"
                r[table][key][1] += 1
            if got != "hidden":
                r["missed"].append((line["id"], kind, got, text[s:e], text))
    return r


def _cell(hidden: int, total: int, markdown: bool) -> str:
    return "" if not total else f"{hidden}/{total}" if not markdown else f"{'🟢' if hidden >= .9 * total else '🟡' if hidden >= .4 * total else '🔴'} {hidden}/{total}"


def show(r: dict, markdown: bool = False) -> None:
    def table(rows: list[tuple[str, str]], kinds: dict[str, str], source: str, corner: str) -> None:
        head = [corner, *kinds.values()]
        body = [[name, *(_cell(*r[source][key, kind], markdown) for kind in kinds)] for key, name in rows]
        total = ["**all**" if markdown else "all"]
        for kind in kinds:
            pairs = [r[source][key, kind] for key, _ in rows]
            total.append(_cell(sum(h for h, _ in pairs), sum(t for _, t in pairs), markdown))
        if markdown:
            print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
            print("\n".join("| " + " | ".join(row) + " |" for row in [*body, total]) + "\n")
        else:
            widths = [max(len(row[i]) for row in [head, *body, total]) for i in range(len(head))]
            print("\n".join("  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip() for row in [head, *body, total]) + "\n")

    countries = {key for key, _ in r["country"]}
    if countries & set(COUNTRIES):
        table([x for x in COUNTRIES.items() if x[0] in countries], BY_COUNTRY, "country", "country")
    table([(x, x) for x in sorted({k for k, _ in r["lang"]})], {**BY_COUNTRY, **EVERYWHERE}, "lang", "language")
    table([(x, x) for x in sorted({k for k, _ in r["shape"]})], {**BY_COUNTRY, **EVERYWHERE}, "shape", "shape")
    pairs = list(r["lang"].values())
    hidden, total = sum(h for h, _ in pairs), sum(t for _, t in pairs)
    print(f"Hidden completely: {hidden}/{total} = {hidden / total:.1%}   (partly: {r['partly']})")
    print(f"False alarms: {r['clean'][0]}/{r['clean'][1]} clean lines")
    print(f"Harmless text hidden beside the values: {r['beside'][0] / max(1, r['beside'][1]):.1%} of its letters and digits")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--layer", choices=("gateway", "mcp", "plugin"), default="gateway")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("-v", action="store_true", help="print what was missed; not for the test set, which nobody reads while writing rules")
    args = ap.parse_args()
    if args.v and any(hashlib.sha256(Path(args.path).read_bytes()).hexdigest() in line for f in Path(__file__).parent.glob("FROZEN_*") for line in
                      f.read_text().splitlines() if line.endswith("test.jsonl")):
        ap.error("the test set is only counted, never read: use -v on dev.jsonl")
    result = score(load(args.path), args.layer)
    show(result, args.markdown)
    if args.v:
        for x in result["missed"]:
            print("MISSED", *x[:4], "|", x[4].replace("\n", "⏎")[:260])
        for x in result["alarms"]:
            print("ALARM", *x)
