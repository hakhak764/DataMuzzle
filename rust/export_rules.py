"""Export the Python filter's rules (patterns, lexicons, Unicode tables) to rust/redact/rules.json.

The Rust prototype reads every pattern and word list from this file instead of keeping its own copy,
so the two filters cannot drift apart silently. Run it after any change to gateway/pii.py, names.py,
secrets.py or normalize.py; CI fails if the committed rules.json is out of date (--check).
"""
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gateway import names as n, normalize as nz, pii, secrets as s  # noqa: E402

OUT = ROOT / "rust" / "redact" / "rules.json"


def ranges(pred):
    out, start = [], None
    for cp in range(0x110000):
        ok = pred(chr(cp))
        if ok and start is None:
            start = cp
        elif not ok and start is not None:
            out.append([start, cp - 1]); start = None
    if start is not None:
        out.append([start, 0x10FFFF])
    return out


def rx(r):
    return {"pattern": r.pattern, "ignorecase": bool(r.flags & 2), "dotall": bool(r.flags & 16)}


def build():
    place_lat = sorted(n.TN_PLACES_LAT, key=len, reverse=True)
    place_ar = sorted([w for w in n.TN_PLACES_AR if " " in w], key=len, reverse=True)
    return {
        "unicode_version": unicodedata.unidata_version,
        "tables": {
            "cf": ranges(lambda c: unicodedata.category(c) == "Cf"),
            "printable": ranges(lambda c: c.isprintable()),
            "space": ranges(lambda c: c.isspace()),
            "decimal": [[cp, unicodedata.decimal(chr(cp))] for cp in range(0x80, 0x110000) if chr(cp).isdecimal()],
        },
        "normalize": {"strip": sorted(nz._STRIP), "spaced": rx(nz._SPACED)},
        "pii": {
            "lookalike": rx(pii._LOOKALIKE),
            "patterns": [[t, rx(r)] for t, r in pii.PATTERNS],
            "b64": rx(pii._B64), "hex": rx(pii._HEX), "pct": rx(pii._PCT),
        },
        "secrets": {
            "pem": rx(s._PEM), "tokens": [rx(r) for r in s._TOKENS], "url_cred": rx(s._URL_CRED),
            "label": rx(s._LABEL), "label_filler": rx(s._LABEL_FILLER), "flag": rx(s._FLAG),
            "placeholder": rx(s._PLACEHOLDER), "entropy_cand": rx(s._ENTROPY_CAND),
        },
        "names": {
            "first_ar": sorted(n.FIRST_AR), "first_lat": sorted(n.FIRST_LAT), "ambig_ar": sorted(n.AMBIG_AR),
            "surnames_lat": sorted(n.SURNAMES_LAT), "surnames_ar": sorted(n.SURNAMES_AR),
            "tn_places_ar": n.TN_PLACES_AR, "tn_places_lat": n.TN_PLACES_LAT,
            "place_lat_sorted": place_lat, "place_ar_sorted": place_ar,
            "cities_ar": sorted(n.CITIES_AR), "cities_lat": sorted(n.CITIES_LAT),
            "stop_ar": sorted(n._STOP_AR), "not_name_lat": sorted(n._NOT_NAME_LAT), "brands_lat": sorted(n._BRANDS_LAT),
            "not_place_ar": sorted(n._NOT_PLACE_AR), "tagger_ignore": sorted(n.TAGGER_IGNORE),
            "re": {k: getattr(n, k) for k in (
                "AR_TITLES", "LAT_TITLES", "LAT_PARTICLES", "AR_LOC_CUES", "LAT_LOC_CUES", "AR_WORD", "LAT_CAP",
                "_EXPL_AR", "_KIN_AR", "_CUE_LAT_I", "_CUE_LAT_S", "_PLACE_PFX_LAT", "_RESID_LAT", "_REL_LAT_STRONG",
                "_REL_LAT_WEAK", "_RESID_AR", "_PLACE_PFX_AR", "_REL_AR_EXTRA", "_CALL_AR")},
        },
    }


if __name__ == "__main__":
    data = json.dumps(build(), ensure_ascii=False, indent=0, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != data:
            sys.exit("rust/redact/rules.json is out of date: run python rust/export_rules.py")
        print("rules.json up to date")
    else:
        OUT.write_text(data, encoding="utf-8")
        print(f"wrote {OUT} ({len(data) // 1024} KB)")
