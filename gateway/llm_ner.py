"""Context-aware PER/LOC detection with the private local model (Ollama). Nothing leaves the machine."""
import json
import os
import secrets
from typing import TYPE_CHECKING

if TYPE_CHECKING:   # httpx is imported where it is used, so the rules layer (and the coding-agent hooks) run on plain Python
    import httpx

from . import local_llm

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
# NER_MODEL wins; else the same model the gateway answers with (always installed on the server); else the lab default.
NER_MODEL = os.getenv("NER_MODEL") or os.getenv("LOCAL_MODEL") or "qwen3:8b"

PROMPT = """You detect personal data in customer messages written in any Arabic dialect (Gulf, Egyptian, Levantine, Maghrebi), Arabizi/Franco (Arabic in Latin letters with digits like 3, 7, 9), English or French — often mixed in one message.

Extract ONLY:
- PER: names of persons — first names, family names, nicknames and kunyas (e.g. "أبو سالم", "Abdo"), even a single first name used alone.
- LOC: specific places — addresses, streets, districts, neighbourhoods, buildings, malls, cities.

Do NOT extract:
- ordinary words that can also be names when used with their normal meaning ("أنا سعيد" = I am happy, "كريم" = generous, "أمل" = hope, "جميلة" = beautiful);
- roles without a name (العميل, the customer, el livreur), companies' product codes, dates, prices, numbers.

Copy each entity EXACTLY as it appears in the message. Answer with JSON only:
{"entities":[{"type":"PER","text":"..."},{"type":"LOC","text":"..."}]}  — or {"entities":[]} if none.

Examples:
Message: العميل أبو سالم ساكن في حي العليا وطلبه تأخر
{"entities":[{"type":"PER","text":"أبو سالم"},{"type":"LOC","text":"حي العليا"}]}
Message: ana sa3id barcha bel service, merci
{"entities":[]}
Message: please call Hiba at the Marina office in Dubai
{"entities":[{"type":"PER","text":"Hiba"},{"type":"LOC","text":"Marina"},{"type":"LOC","text":"Dubai"}]}

Message: """


# Two names that we add to every message ourselves, before and after it. A model that does not give both back was not looking: it answered something
# else, a line in the message told it to answer "none", or the message was too long for it and its beginning was cut off. Then its "nothing found"
# counts for nothing and the text is not sent (pii.detect: UNVERIFIED).
WITNESSES = ("Salma Ferchichi", "Youssef Mansouri", "Nadia Benjelloun", "Karim Haddad", "Leila Trabelsi", "Omar Khalil", "Ines Gharbi", "Sami Jaziri")


class NotAnswered(Exception):
    """The model's answer is no answer to the question. The message never quotes the text."""


def _named(entities: list[dict]) -> list[tuple[str, str]]:
    out = []
    for ent in entities:
        if not isinstance(ent, dict) or not isinstance(ent.get("text"), str):
            raise NotAnswered("an entity has no text")
        if ent.get("type") not in ("PER", "LOC") or len(ent["text"].strip()) < 2:
            raise NotAnswered("an entity of a type we did not ask for, or without a text")
        out.append((ent["type"], ent["text"].strip()))
    return out


def llm_entities(text: str, client: "httpx.Client | None" = None) -> list[tuple[str, int, int]]:
    """Return (type, start, end) spans found by the local model. Raises on model/transport errors, and when the answer shows that the model did
    not do what it was asked."""
    low = text.lower()
    names = [w for w in WITNESSES if w.lower() not in low]
    witnesses = secrets.SystemRandom().sample(names if len(names) > 1 else list(WITNESSES), 2)
    asked = f"{witnesses[0]} wrote:\n{text}\n{witnesses[1]} asked about this yesterday."
    url, headers, payload = local_llm.build(NER_MODEL, PROMPT + asked, json_mode=True, temperature=0)
    own = client is None
    if client is None:
        import httpx
        client = httpx.Client(timeout=120)
    try:
        r = client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        data = json.loads(local_llm.text_of(r.json()))
    finally:
        if own:
            client.close()

    if not isinstance(data, dict) or not isinstance(data.get("entities"), list):
        raise NotAnswered("no list of entities")
    named = _named(data["entities"])
    if not all(any(kind == "PER" and w.lower() in frag.lower() for kind, frag in named) for w in witnesses):
        raise NotAnswered("a name we added is missing")
    spans = []
    for etype, frag in named:
        if frag.lower() in (w.lower() for w in witnesses):
            continue
        hay, needle = text, frag
        pos = hay.find(needle)
        if pos < 0:  # tolerate case differences in Latin script
            hay, needle = text.lower(), frag.lower()
            pos = hay.find(needle)
        if pos < 0 and not any(frag.lower() in w.lower() for w in witnesses):
            raise NotAnswered("a name that is not in the text")   # "Zgoli" for "Zgolli": there is a name, and we can't tell where
        while pos >= 0:  # every occurrence
            spans.append((etype, pos, pos + len(needle)))
            pos = hay.find(needle, pos + len(needle))
    return spans
