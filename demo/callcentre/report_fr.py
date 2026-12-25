"""Rapport de preuve en français (2 pages A4) à partir du journal d'audit et du registre de sortie. Les chiffres viennent
du journal et de la capture, jamais d'un texte écrit à l'avance ; ce qui échoue est écrit tel quel."""
import html
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gateway.report import analyse  # noqa: E402

# One place for the public-corpus figures quoted to clients. Source: BENCHMARK.md; tests/test_audit_runner.py fails if they drift apart.
CORPUS_FR = ("Sur des textes de presse publics (BENCHMARK.md du dépôt, mesure du 22 décembre 2026, règles v0.9), les règles seules ne "
             "détectent rien dans 52 % des phrases arabes et 32 % des phrases françaises qui contiennent un nom ou un lieu ; avec le "
             "tagger appris (optionnel), 13 % et 9 %.")

NAMES = {"I1": "Aucune requête où des données personnelles ont été détectées n'est partie vers un modèle externe",
         "I2": "Chaque appel externe est comptabilisé (ce qui est sorti, combien)",
         "I3": "Le journal est une chaîne signée (HMAC) ininterrompue, conforme à l'ancre conservée hors serveur",
         "I4": "Le journal ne contient que des métadonnées (jamais le texte des conversations)"}


def _ev_fr(k, ok, ev, a):
    n = re.findall(r"\d+", ev)
    if k == "I1":
        return f"requêtes avec données personnelles détectées, envoyées à l'extérieur : {n[-1] if n else '?'}"
    if k == "I2":
        return f"enregistrements sans trace de sortie cohérente : {n[-1] if n else '?'}"
    if k == "I3":
        return f"{a['entries']} entrées, chaîne intacte" if ok else "chaîne rompue : " + ev
    return "champs inattendus : aucun" if ok else "champs inattendus : " + ev


def _norm(s):
    return re.sub(r"[\s.\-]", "", s).lower()


def _found_in(value, texts):
    nv = _norm(value)
    return any(nv in _norm(t) for t in texts)


def build_report(log, key, anc, calls, rows, egress, layers):
    a = analyse(log, key, anc)
    out_all = [t for r in rows for t in r["sent"]]
    from calls_fr import seeded
    per_call, leaked = [], []
    n_seeded = n_seen = 0
    for call in calls:
        rs = [r for r in rows if r["call"] == call["id"]]
        sv = seeded(call)
        seen = [(t, v) for t, v in sv if _found_in(v, [x for r in rs for x in r["sent"]])]
        n_seeded += len(sv)
        n_seen += len(seen)
        leaked += [(call["id"], t) for t, v in seen]
        routes = Counter(r["route"] for r in rs)
        types = sorted({t for r in rs for t in r["pii"]})
        per_call.append(dict(id=call["id"], centre=call["centre"], sector=call["sector"], n=len(rs),
                             local=routes.get("local", 0), ext=routes.get("frontier", 0), types=types,
                             seeded=len(sv), seen=len(seen), seen_types=[t for t, _ in seen]))
    n_req = len(rows)
    n_ext = sum(1 for r in rows if r["route"] == "frontier")
    n_local = n_req - n_ext
    pii_rows = [r for r in rows if r["has_pii"]]
    pii_local = sum(1 for r in pii_rows if r["route"] != "frontier")
    traps = [r for r in rows if r["kind"] == "cas piège"]
    traps_caught = sum(1 for r in traps if r["route"] != "frontier")
    inv_ok = a["ok"]
    mode = "RÉEL (modèle privé = Ollama local, couche contexte activée)" if layers["mode"] == "live" else "SIMULÉ (modèles factices ; détection par règles seulement)"
    L = []   # (kind, payload)  kind in h1,h2,p,table,li,warn
    L.append(("h1", "Rapport de preuve IA — centres d'appels (démonstration)"))
    L.append(("warn", "DONNÉES 100 % SYNTHÉTIQUES — démonstration. Tous les noms, numéros, adresses, IBAN et détails de santé sont inventés."))
    L.append(("p", f"Gateway v{layers['version']} · mode : {mode} · {n_req} requêtes issues de {len(calls)} conversations de centres d'appels fictifs "
                   f"(clients en France) · {a['entries']} entrées de journal · durée du test : {layers['elapsed_s']} s"))
    L.append(("h2", f"1. Verdict : {'TOUS LES INVARIANTS TIENNENT' if inv_ok else '⚠ UN INVARIANT A ÉCHOUÉ'}"))
    L.append(("table", (["#", "Garantie vérifiée automatiquement", "Résultat", "Preuve"],
                        [[k, NAMES[k], "tient" if ok else "ÉCHEC", _ev_fr(k, ok, ev, a)] for k, (ok, ev) in a["inv"].items()])))
    L.append(("h2", "2. Ce qui a quitté la machine"))
    L.append(("li", [
        f"Requêtes : {n_req} · restées sur le modèle privé : {n_local} · parties vers le modèle externe : {n_ext} (capture intégrale dans egress_capture.txt).",
        f"Requêtes contenant des données personnelles : {len(pii_rows)} — gardées en privé : {pii_local}.",
        f"Valeurs sensibles semées dans les conversations : {n_seeded} — retrouvées dans ce qui est sorti : {n_seen}"
        + ("" if not leaked else " (" + ", ".join(f"appel {i} : {t}" for i, t in leaked) + ")") + ".",
        f"Cas pièges (nom du client placé dans une question générale, sans formule d'appel) : {len(traps)} — bloqués : {traps_caught}"
        + ("" if traps_caught == len(traps) else " — les autres ont été envoyés à l'extérieur : c'est la limite de la détection par règles, voir §4") + ".",
    ]))
    L.append(("h2", "3. Résultat par conversation"))
    L.append(("table", (["Appel", "Centre (fictif)", "Secteur", "Req.", "Privé", "Externe", "Types détectés", "Valeurs semées → sorties"],
                        [[str(p["id"]), p["centre"], p["sector"], str(p["n"]), str(p["local"]), str(p["ext"]), ", ".join(p["types"]) or "—",
                          f"{p['seeded']} → {p['seen']}" + (f" ({', '.join(p['seen_types'])})" if p["seen"] else "")] for p in per_call])))
    L.append(("h2", "4. Qualité de détection : ce qui est mesuré et ce qui ne l'est pas"))
    tagger = "activé" if layers["tagger"] else "non activé"
    L.append(("li", [
        f"Couches actives dans ce test : règles (formats, IBAN, téléphones, secrets…) ; modèle local de contexte : {'oui (' + layers['local_model'] + ')' if layers['llm'] else 'non'} ; tagger appris : {tagger}.",
        CORPUS_FR + " La détection n'est jamais à 100 %.",
        "La couche « modèle local de contexte » n'a pas encore été mesurée sur un serveur de production ; ses résultats ne sont pas annoncés ici.",
        "Les noms sans formule d'appel (« cas pièges ») sont le point faible connu des règles ; la politique « en cas de doute, rester en privé » limite le risque sans l'annuler.",
    ]))
    L.append(("h2", "5. Ce que ce rapport prouve — et ne prouve pas"))
    L.append(("li", [
        "Il prouve ce que la passerelle a enregistré et que cet enregistrement n'a pas été modifié après coup (chaîne signée + ancre hors serveur). Vérification indépendante : python -m gateway.verify_audit audit.jsonl --key-file <clé> --anchor " + (anc if anc else "<N:HASH>"),
        "Il ne prouve pas que tout identifiant a été trouvé, ni que la machine n'a pas été compromise. Ce n'est pas un certificat de conformité juridique.",
        "Mise en regard avec les exigences (consentement au démarchage téléphonique, règlement européen sur l'IA, protection des données) : à faire valider par un juriste ; ce document fournit des éléments de preuve techniques, pas une qualification juridique.",
    ]))
    L.append(("h2", "Annexe — détail des 32 requêtes".replace("32", str(n_req))))
    L.append(("table", (["Appel", "Demande", "Route", "Raison (journal)", "Types détectés", "Caractères sortis"],
                        [[str(r["call"]), r["kind"], "privé" if r["route"] != "frontier" else "EXTERNE", r["reason"], ", ".join(r["pii"]) or "—",
                          str(sum(len(x) for x in r["sent"]))] for r in rows])))
    summary = dict(n_requests=n_req, n_local=n_local, n_external=n_ext, seeded=n_seeded, seen_out=n_seen, invariants_ok=inv_ok,
                   traps=len(traps), traps_caught=traps_caught, leaked=leaked, per_call=per_call)
    return dict(md=_md(L), html=_html(L), summary=summary)


def _md(L):
    o = []
    for k, p in L:
        if k == "h1":
            o += [f"# {p}", ""]
        elif k == "h2":
            o += [f"## {p}", ""]
        elif k in ("p", "warn"):
            o += [f"**{p}**" if k == "warn" else p, ""]
        elif k == "li":
            o += [f"- {x}" for x in p] + [""]
        elif k == "table":
            h, rows = p
            o += ["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]
    return "\n".join(o)


_CSS = """@page{size:A4;margin:12mm}body{font:10px/1.35 -apple-system,Segoe UI,Arial,sans-serif;color:#1a1a1a;margin:0}
h1{font-size:17px;margin:0 0 4px}h2{font-size:12px;margin:10px 0 3px;border-bottom:1px solid #bbb;padding-bottom:1px}
.warn{background:#fff3cd;border:1px solid #e0b100;padding:4px 6px;font-weight:600;margin:4px 0}
table{border-collapse:collapse;width:100%;margin:3px 0}th,td{border:1px solid #bbb;padding:2px 4px;text-align:left;vertical-align:top}
th{background:#eee}ul{margin:2px 0 2px 14px;padding:0}li{margin:1px 0}.bad{color:#b00020;font-weight:700}.ok{color:#0a7a32;font-weight:700}"""


def _html(L):
    title = html.escape(next(p for k, p in L if k == "h1"))
    o = [f"<!doctype html><html lang='fr'><meta charset='utf-8'><title>{title}</title><style>{_CSS}</style><body>"]
    for k, p in L:
        if k == "h1":
            o.append(f"<h1>{html.escape(p)}</h1>")
        elif k == "h2":
            o.append(f"<h2{' style=\"page-break-before:always\"' if p.startswith('Annexe') else ''}>{html.escape(p)}</h2>")
        elif k == "warn":
            o.append(f"<div class='warn'>{html.escape(p)}</div>")
        elif k == "p":
            o.append(f"<p>{html.escape(p)}</p>")
        elif k == "li":
            o.append("<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in p) + "</ul>")
        elif k == "table":
            h, rows = p

            def cell(x):
                cls = " class='ok'" if x == "tient" else " class='bad'" if x == "ÉCHEC" else ""
                return f"<td{cls}>{html.escape(x)}</td>"
            o.append("<table><tr>" + "".join(f"<th>{html.escape(x)}</th>" for x in h) + "</tr>" +
                     "".join("<tr>" + "".join(cell(x) for x in r) + "</tr>" for r in rows) + "</table>")
    o.append("</body></html>")
    return "".join(o)
