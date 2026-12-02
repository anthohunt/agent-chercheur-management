#!/usr/bin/env python3
"""Contrôle, par programme, de ce qui est contrôlable dans les indicateurs validés par l'utilisateur (02/12/2026) :
chaque semaine au moins 3 pistes nouvelles, chacune tirée d'une source de moins de 3 mois, jamais proposée avant
(même idée ou même source, contre pistes.json), hors domaines exclus (Medium, LinkedIn) ; chaque piste complète
(source datée, idée, chez toi, essai, gain, effort, risque) et sa source qui répond. Plus le minimum d'effort
(recherches web et pages lues, comptées dans la session de Claude).

usage : verifier.py <rapport.json> <pistes.json> <AAAA-MM-JJ du passage> <session.jsonl> <min_recherches> <min_pages> [min_pistes]
Écrit sur la sortie : {"ok", "manque", "valides", "ecartees", "lu", "effort", "resume"}."""
import calendar, datetime, json, re, sys, unicodedata, urllib.error, urllib.request
from urllib.parse import urlsplit

DOMAINES = {"aiguillage", "suivi", "decisions", "ressources", "communication"}
CHAMPS = ("titre", "idee", "chez_toi", "essai", "gain", "effort", "risque")
EXCLUS = ("medium.com", "linkedin.com", "lnkd.in", "towardsdatascience.com")   # cadre de sources validé le 02/12
MAX_PISTES, MIN_PISTES, AGE_MAX = 5, 3, 92   # jours : « source de moins de 3 mois »


def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[*_`«»\"“”’']", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def mots(t):
    return {m for m in re.findall(r"[a-z0-9]+", norm(t)) if len(m) > 3}


def proche(a, b, seuil=0.6):
    A, B = mots(a), mots(b)
    return bool(A and B) and len(A & B) / len(A | B) >= seuil


def repond(url):
    """True si l'adresse existe (2xx, 3xx, ou refus d'accès aux robots 401/403/429) ; False si introuvable."""
    for methode in ("HEAD", "GET"):
        try:
            r = urllib.request.Request(url, method=methode, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) chercheur-management"})
            with urllib.request.urlopen(r, timeout=25) as rep:
                return rep.status < 400
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                return True
            if e.code in (404, 410):
                return False
        except Exception:
            pass
    return False


def effort(session):
    n = {"recherches": 0, "pages": 0, "refus_garde": 0}
    try:
        for ligne in open(session, encoding="utf-8"):
            try:
                o = json.loads(ligne)
            except ValueError:
                continue
            msg = o.get("message") or {}
            if not isinstance(msg.get("content"), list):
                continue
            for b in msg["content"]:
                if o.get("type") == "assistant" and b.get("type") == "tool_use":
                    if b.get("name") == "WebSearch":
                        n["recherches"] += 1
                    elif b.get("name") == "WebFetch":
                        n["pages"] += 1
                elif b.get("type") == "tool_result" and "Recherche refusée" in str(b.get("content")):
                    n["refus_garde"] += 1
    except OSError:
        pass
    n["recherches"] = max(0, n["recherches"])
    return n


def date_source(s):
    """AAAA-MM-JJ (ou AAAA-MM : dernier jour du mois) → date, sinon None."""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", str(s or "").strip()[:10])
    if not m:
        return None
    a, mo = int(m.group(1)), int(m.group(2))
    try:
        return datetime.date(a, mo, int(m.group(3)) if m.group(3) else calendar.monthrange(a, mo)[1])
    except ValueError:
        return None


def hote(u):
    try:
        return (urlsplit(u).hostname or "").lower()
    except ValueError:
        return ""


def exclu(u):
    h = hote(u)
    return any(h == d or h.endswith("." + d) for d in EXCLUS)


def cle_url(u):
    """Adresse comparable : sans schéma, www, fragment, paramètres ni / final ; arXiv sans numéro de version."""
    try:
        s = urlsplit(str(u or "").strip())
    except ValueError:
        return ""
    h = (s.hostname or "").lower()
    h = h[4:] if h.startswith("www.") else h
    p = re.sub(r"/+$", "", s.path)
    if h.endswith("arxiv.org"):
        p = re.sub(r"^/(abs|pdf|html)/", "/abs/", re.sub(r"v\d+(\.pdf)?$", "", p))
    return h + p


def urls_de(p):
    """Toutes les adresses de sources d'une piste, ancien format (sources: [...]) comme nouveau (source: {...})."""
    L = [s.get("url", "") for s in (p.get("sources") or []) if isinstance(s, dict)]
    if isinstance(p.get("source"), dict):
        L.append(p["source"].get("url", ""))
    return {cle_url(u) for u in L if u}


def main():
    rapport, histo, jour, session, min_r, min_p = sys.argv[1:7]
    min_r, min_p = int(min_r), int(min_p)
    min_pistes = int(sys.argv[7]) if len(sys.argv) > 7 else MIN_PISTES
    J = datetime.date.fromisoformat(jour)
    out = {"ok": False, "manque": [], "valides": [], "ecartees": [], "lu": [], "effort": effort(session), "resume": ""}
    try:
        r = json.load(open(rapport, encoding="utf-8"))
    except (OSError, ValueError) as e:
        out["manque"].append("sortie/rapport.json absent ou illisible (%s)" % type(e).__name__)
        r = {}
    try:
        anciennes = json.load(open(histo, encoding="utf-8"))
    except (OSError, ValueError):
        anciennes = []
    out["resume"] = str(r.get("resume", ""))[:600]
    deja = [(a.get("titre", ""), urls_de(a)) for a in anciennes]
    cache = {}
    for p in (r.get("pistes") or [])[:10]:
        if not isinstance(p, dict):
            continue
        titre = str(p.get("titre", "")).strip()
        s = p.get("source") if isinstance(p.get("source"), dict) else {}
        u = str(s.get("url", "")).strip()
        d = date_source(s.get("date"))
        raison = None
        if str(p.get("domaine", "")).strip().lower() not in DOMAINES:
            raison = "domaine absent ou inconnu (%s)" % ", ".join(sorted(DOMAINES))
        elif any(not (p.get(c) if isinstance(p.get(c), dict) else str(p.get(c, "")).strip()) for c in CHAMPS):
            raison = "il manque un des champs exigés (titre, idée, chez toi, essai, gain, effort, risque)"
        elif not s.get("titre") or not u.startswith("https://"):
            raison = "source sans titre ou sans adresse https"
        elif exclu(u):
            raison = "source d'un domaine exclu (%s)" % hote(u)
        elif not d:
            raison = "source sans date lisible (AAAA-MM-JJ)"
        elif d > J + datetime.timedelta(days=1):
            raison = "date de la source dans le futur (%s)" % d
        elif (J - d).days > AGE_MAX:
            raison = "source de plus de 3 mois (%s)" % d
        else:
            if u not in cache:
                cache[u] = repond(u)
            if not cache[u]:
                raison = "la source ne répond pas (adresse introuvable)"
            else:
                k = cle_url(u)
                for t, us in deja + [(v["titre"], urls_de(v)) for v in out["valides"]]:
                    if k in us:
                        raison = "source déjà citée (piste « %s »)" % t[:80]
                        break
                    if proche(titre, t):
                        raison = "déjà proposée (proche de « %s »)" % t[:80]
                        break
                if not raison:
                    out["valides"].append(dict(p, domaine=str(p["domaine"]).strip().lower(), titre=titre,
                                               source=dict(s, date=d.isoformat(), repond=True)))
                    if len(out["valides"]) >= MAX_PISTES:
                        break
                    continue
        out["ecartees"].append({"titre": titre[:120], "url": u, "raison": raison})
    # Sources lues : celles des pistes gardées sont « retenues », celles des pistes écartées le sont avec la raison du contrôle
    gardees = {cle_url(v["source"]["url"]) for v in out["valides"]}
    refus = {cle_url(e["url"]): e["raison"] for e in out["ecartees"] if e.get("url")}
    vus = set()
    for x in (r.get("lu") or [])[:60]:
        if not isinstance(x, dict) or not x.get("url"):
            continue
        k = cle_url(x["url"])
        if k in vus:
            continue
        vus.add(k)
        y = {c: str(x.get(c, ""))[:400] for c in ("titre", "url", "date", "ligne", "raison")}
        y["retenu"] = k in gardees
        if not y["retenu"] and x.get("retenu"):
            y["raison"] = "écartée au contrôle : " + refus.get(k, "piste non gardée")
        elif not y["retenu"] and exclu(x["url"]):
            y["raison"] = y["raison"] or "domaine exclu"
        out["lu"].append(y)
    for v in out["valides"]:   # une source retenue absente de « lu » y est ajoutée
        if cle_url(v["source"]["url"]) not in vus:
            s = v["source"]
            out["lu"].insert(0, {"titre": s.get("titre", ""), "url": s["url"], "date": s["date"], "ligne": v.get("idee", "")[:300], "raison": "", "retenu": True})
    if len(out["valides"]) < min_pistes:
        out["manque"].append("%d piste(s) valable(s), il en faut au moins %d" % (len(out["valides"]), min_pistes) + (
            " (" + " ; ".join("%s : %s" % (e["titre"][:60] or "sans titre", e["raison"]) for e in out["ecartees"]) + ")" if out["ecartees"] else ""))
    e = out["effort"]
    if e["recherches"] < min_r:
        out["manque"].append("%d recherches web faites, il en faut au moins %d" % (e["recherches"], min_r))
    if e["pages"] < min_p:
        out["manque"].append("%d pages lues, il en faut au moins %d" % (e["pages"], min_p))
    out["ok"] = not out["manque"]
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
