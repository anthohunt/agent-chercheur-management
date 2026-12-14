#!/usr/bin/env python3
"""Contrôle, par programme, de ce qui est contrôlable dans les indicateurs validés par l'utilisateur (02/12/2026) :
chaque semaine au moins 3 pistes nouvelles, chacune tirée d'une source de moins de 3 mois, jamais proposée avant
(même idée ou même source, contre pistes.json), hors domaines exclus (Medium, LinkedIn) ; chaque piste complète
(source datée, idée, chez toi, essai, gain, effort, risque) et sa source qui répond. Plus le minimum d'effort
(recherches web et pages lues, comptées dans la session de Claude).

usage : verifier.py <rapport.json> <pistes.json> <AAAA-MM-JJ du passage> <session.jsonl> <min_recherches> <min_pages> [min_pistes]
Écrit sur la sortie : {"ok", "manque", "valides", "ecartees", "lu", "effort", "resume"}."""
import calendar, datetime, json, os, re, sys, time, unicodedata, urllib.error, urllib.request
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
    g = os.environ.get("GARDE_JOURNAL")   # journal de la garde : il fait foi (07/12 : 7 refus au journal, 6 lus dans la session)
    if g and os.path.exists(g):
        n["refus_garde"] = sum(1 for l in open(g, encoding="utf-8") if l.strip())
    return n


def ouvertes(session):
    """Adresses vraiment ouvertes (WebFetch) pendant le passage, sous forme comparable."""
    out = set()
    try:
        for ligne in open(session, encoding="utf-8"):
            try:
                o = json.loads(ligne)
            except ValueError:
                continue
            for b in ((o.get("message") or {}).get("content") or []) if o.get("type") == "assistant" else []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "WebFetch":
                    out.add(cle_url((b.get("input") or {}).get("url")))
    except OSError:
        pass
    return out


def auteurs_page(u):
    """Auteurs lus à la source (07/12 : « non repris » alors qu'ils étaient sur la page) : API arXiv (3 s entre deux
    appels, sa règle), sinon balises citation_author / author de la page. "" si introuvable."""
    noms = []
    m = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", u)
    if m:
        try:
            time.sleep(3)
            x = urllib.request.urlopen("https://export.arxiv.org/api/query?id_list=" + m.group(1), timeout=25).read().decode("utf-8", "replace")
            noms = re.findall(r"<author>\s*<name>([^<]+)</name>", x)
        except Exception:
            pass
        u = "https://arxiv.org/abs/" + m.group(1)
    if not noms:
        try:
            r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) chercheur-management"})
            x = urllib.request.urlopen(r, timeout=25).read(400000).decode("utf-8", "replace")
            noms = re.findall(r'<meta[^>]+name=["\'](?:citation_author|author)["\'][^>]+content=["\']([^"\']+)', x, re.I)
        except Exception:
            return ""
    noms = [n.replace(",", " ").split()[0] if "," in n else n.strip().split()[-1] for n in noms if n.strip()]
    return "" if not noms else ", ".join(noms[:4]) + (" et al." if len(noms) > 4 else "")


def auteurs_justes(ecrit, page):
    """14/12 : « autes », « X (à confirmer) » passaient. Les auteurs lus à la source font foi : l'écrit est gardé s'il
    nomme au moins un des noms de la page, sinon remplacé par ceux de la page."""
    noms = {norm(n) for n in re.findall(r"[^\W\d_][\w'-]{2,}", page) if n.lower() not in ("al",)}
    return bool(noms & {norm(n) for n in re.findall(r"[^\W\d_][\w'-]{2,}", ecrit or "")})

SANS_AUTEUR = re.compile(r"^\s*$|non (repris|list|indiqu|disponible|pr[ée]cis|lu)|inconnu|illisible|confirmer|\bn/?a\b|\?", re.I)
RIEN_LU = re.compile(r"rien (de )?lu|rien trouv|pas lu|non lu", re.I)   # 14/12 : « Rien de lu » dans le chez toi
MOTIFS = re.compile(r"auteur|illisible|non v[ée]rifiable", re.I)          # 14/12 : 7 sources écartées pour « auteur non vérifiable »
# essai qui toucherait au système en service (07/12 : « redémarrer 5 sessions », « script pour un vrai chantier »)
ESSAI_RISQUE = re.compile(r"\b(red[ée]marrer|relancer|arr[êe]ter|fermer|supprimer|effacer|envoyer)\b|en service|en production|vrais? chantiers?|vraies sessions", re.I)
ESSAI_A_PART = re.compile(r"copie|journa|pass[ée]|historique|archiv|rejou|simul|faux|fictif|test|à blanc|hors service", re.I)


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
    vues = ouvertes(session)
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
        elif vues and cle_url(u) not in vues:
            raison = "source jamais ouverte pendant le passage (recopie l'adresse exacte que tu as lue)"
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
                    a = auteurs_page(u)
                    if a and (SANS_AUTEUR.search(str(s.get("auteurs") or "")) or not auteurs_justes(s.get("auteurs"), a)):
                        s = dict(s, auteurs=a)   # donnée réparée par programme : les noms de la source
                    if SANS_AUTEUR.search(str(s.get("auteurs") or "")):
                        out["manque"].append("« %s » : auteurs absents, lis-les sur la page de la source (ligne « Auteurs : »)" % titre[:60])
                    if not re.search(r"\d", str(s.get("mesure", ""))):
                        out["manque"].append("« %s » : source.mesure manque (ce que la source a mesuré, sur quoi, avec ses chiffres)" % titre[:60])
                    if not re.search(r"\d", str(p.get("chez_toi", ""))) or RIEN_LU.search(str(p.get("chez_toi", ""))):
                        out["manque"].append("« %s » : le « chez toi » n'a ni date ni chiffre tiré de contexte/" % titre[:60])
                    if re.match(r"\s*existe d[ée]j[àa]", str(p.get("chez_toi", "")), re.I):   # 14/12 : piste déjà en place
                        out["manque"].append("« %s » : le « chez toi » dit que ça existe déjà : retire la piste" % titre[:60])
                    if ESSAI_RISQUE.search(str(p.get("essai", ""))) or not ESSAI_A_PART.search(str(p.get("essai", ""))):
                        out["manque"].append("« %s » : l'essai touche au système en service ; refais-le sur une copie ou des journaux passés" % titre[:60])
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
        if vues and k not in vues:   # 07/12 : /research/… écrit pour /engineering/… ouvert
            fin = k.rsplit("/", 1)[-1]
            same = [v for v in vues if fin and v.rsplit("/", 1)[-1] == fin and v.split("/")[0] == k.split("/")[0]]
            if len(same) == 1:
                x = dict(x, url="https://" + same[0]); k = same[0]
        if k in vus:
            continue
        vus.add(k)
        y = {c: str(x.get(c, ""))[:400] for c in ("titre", "url", "date", "ligne", "raison")}
        y["retenu"] = k in gardees
        if not x.get("retenu") and MOTIFS.search(y["raison"]):
            out["manque"].append("« %s » écartée pour « %s » : ce n'est pas un motif (les auteurs sont sur la ligne « Auteurs : » de la page)" % (y["titre"][:50], y["raison"][:40]))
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
