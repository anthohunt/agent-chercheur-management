#!/usr/bin/env python3
"""Registre des pistes du chercheur du management (donnees/pistes.json, hors dépôt).
Chaque piste : id (M<jjmm>-n), date, domaine, titre, source {titre, url, date, auteurs, publie}, idee, chez_toi, essai,
gain, effort, risque, statut (attente | oui | non | appliquee), decision {date, citation}, adoptee_le, appliquee_le ;
plus, pour le tableau des agents, preuve (la source en une ligne) et preuves [{texte, url}].
Les pistes d'avant le 02/12/2026 (relecture de la journée du manager) gardent leurs anciens champs (fait, sources…).

  pistes.py historique  <pistes.json>                         → markdown pour l'agent
  pistes.py reponses    <pistes.json> <reponses.json>         → applique les décisions prises en session ;
                                                                imprime « RETENUE <id> <titre> » pour chaque nouveau oui
  pistes.py decider     <pistes.json> <id> <oui|non|appliquee> [citation]
  pistes.py enregistrer <pistes.json> <verif.json> <AAAA-MM-JJ> <rapport.json>
  pistes.py indicateurs <pistes.json> <rapport.json>          → les indicateurs (JSON)
  pistes.py series      [<pistes.json>]                       → les contrôles passage par passage (JSON, tableau des agents)

Indicateur principal (Anthony, 06/12/2026) : « tes interventions de manager : combien de fois par semaine tu dois
recadrer un agent ou le MANAGER », compté dans ses conversations par le relevé des frustrations (catégories rien_fait_lent
et agent_mal_gere), pour 100 de ses messages ; objectif ≤ 2. Le mesureur est le module frustrations du tableau des
agents (variable TABLEAU_AGENTS, par défaut ~/agents-permanents-dash) ; jamais déclaré par l'agent.
Les deux indicateurs du 02/12 (pistes nouvelles ≥ 3, pistes mises en place ≥ 25 %) restent comme contrôles."""
import datetime, json, os, sys

ICI = os.path.dirname(os.path.abspath(__file__))
TABLEAU = os.environ.get("TABLEAU_AGENTS") or os.path.expanduser("~/agents-permanents-dash")
OBJECTIF_RECADRAGES = 2

STATUTS = ("oui", "non", "appliquee")
NOMS = {"aiguillage": "Aiguillage du travail", "suivi": "Suivi des sessions et des agents",
        "decisions": "Décisions et délégation", "ressources": "Machines, comptes et coût",
        "communication": "Messages et rapports"}
CHAMPS = ("domaine", "titre", "source", "idee", "chez_toi", "essai", "gain", "effort", "risque", "risque_detail")
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def lire(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError):
        return []


def ecrire(f, d):
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def jour(s):
    try:
        return datetime.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def urls(p):
    L = [s.get("url", "") for s in (p.get("sources") or []) if isinstance(s, dict)]
    if isinstance(p.get("source"), dict):
        L.insert(0, p["source"].get("url", ""))
    return [u for u in L if u]


def historique(f):
    P = lire(f)
    print("# Pistes déjà proposées\n")
    if not P:
        print("Aucune pour l'instant : c'est le premier passage.")
        return
    print("Ne repropose ni ces idées ni ces sources.\n")
    for e in NOMS:
        print("- %s : %d piste(s)" % (NOMS[e], sum(1 for p in P if p.get("domaine") == e)))
    for e in NOMS:
        L = [p for p in P if p.get("domaine") == e]
        if not L:
            continue
        print("\n## %s\n" % NOMS[e])
        for p in L[-40:]:
            d = p.get("decision") or {}
            st = {"attente": "en attente de réponse", "oui": "ADOPTÉE", "non": "REFUSÉE", "appliquee": "MISE EN PLACE"}.get(p.get("statut"), "?")
            print("- **%s** %s (%s) : %s" % (p["id"], p.get("titre", ""), st, str(p.get("idee", ""))[:300]))
            if d.get("citation"):
                print("  - réponse de l'utilisateur : « %s »" % d["citation"][:300])
            for u in urls(p)[:3]:
                print("  - source : %s" % u)


def decider(f, pid, statut, citation="", date=None):
    if statut not in STATUTS:
        sys.exit("statut inconnu : %s (oui, non, appliquee)" % statut)
    P = lire(f)
    for p in P:
        if p["id"].upper() == pid.upper():
            quand = date or datetime.datetime.now().astimezone().isoformat(timespec="minutes")
            if statut == "appliquee" or p.get("statut") in ("attente", None):
                avant = p.get("decision") or {}
                if statut == "appliquee":   # garde la date du oui (délai entre oui et mise en place)
                    if p.get("statut") == "oui" and not p.get("adoptee_le"):
                        p["adoptee_le"] = avant.get("date", "")
                    p["appliquee_le"] = quand
                elif statut == "oui":
                    p["adoptee_le"] = quand
                p["statut"] = statut
                p["decision"] = {"date": quand, "citation": citation or avant.get("citation", "")}
                ecrire(f, P)
                print("%s : %s" % (p["id"], statut))
                if statut == "oui":
                    print("RETENUE %s %s" % (p["id"], p.get("titre", "")))
            return True
    print("piste inconnue : %s" % pid)
    return False


def reponses(f, rf):
    for r in lire(rf):
        decider(f, r["id"], r["decision"], r.get("citation", ""), r.get("date"))


def ligne_source(s):
    """« Lumer et al., Don't Break the Cache, arXiv, janvier 2026 » (texte simple)."""
    d = jour(s.get("date")) or jour(str(s.get("date", "")) + "-01")
    return ", ".join(x for x in (s.get("auteurs"), s.get("titre"), s.get("publie"),
                                 "%s %d" % (MOIS[d.month - 1], d.year) if d else "") if x)


def enregistrer(f, vf, j, sortie, *_):
    P = lire(f)
    v = json.load(open(vf, encoding="utf-8"))
    pref = "M" + j[8:10] + j[5:7]
    n = max([int(p["id"].split("-")[1]) for p in P if p["id"].startswith(pref + "-")] or [0])
    nouvelles = []
    for p in v.get("valides", []):
        n += 1
        x = {"id": "%s-%d" % (pref, n), "date": j, "statut": "attente", "decision": {}}
        for k in CHAMPS:
            if k in p:
                x[k] = p[k]
        s = x.get("source") or {}
        x["preuve"] = ligne_source(s)
        x["preuves"] = [{"texte": (s.get("titre") or "la source")[:60], "url": s["url"]}] if s.get("url") else []
        nouvelles.append(x)
    ecrire(f, P + nouvelles)
    jj = datetime.date.fromisoformat(j)
    quand = "%d %s" % (jj.day, MOIS[jj.month - 1])
    sujet = ("Management d'agents : %d piste%s de la semaine (%s)" % (len(nouvelles), "s" if len(nouvelles) > 1 else "", quand)) \
        if nouvelles else "Management d'agents : aucune piste solide cette semaine (%s)" % quand
    ecrire(sortie, {"date": j, "sujet": sujet, "ok": v.get("ok", False), "resume": v.get("resume", ""),
                    "pistes": nouvelles, "lu": v.get("lu", []), "ecartees": v.get("ecartees", []),
                    "manque": v.get("manque", []), "effort": v.get("effort", {})})
    print("%d piste(s) enregistrée(s) : %s" % (len(nouvelles), ", ".join(p["id"] for p in nouvelles) or "aucune"))


def recadrages(J=None):
    """Indicateur principal : recadrages pour 100 messages de la dernière semaine finie avant J (lundi), et la tendance.
    None si le relevé des frustrations n'est pas lisible sur cette machine."""
    try:
        sys.path.insert(0, TABLEAU)
        import frustrations  # noqa: E402
        S = frustrations.recadrages_manager_semaines()
    except Exception:
        return None
    J = J or datetime.date.today()
    lundi = (J - datetime.timedelta(days=J.weekday())).isoformat()
    return [s for s in S if s["semaine"] < lundi and s["taux"] is not None]


def mises_en_place(P, J, exclus=()):
    """Pistes mises en place parmi celles proposées les 4 semaines avant J (hors celles du passage)."""
    F = [p for p in P if p.get("id") not in exclus and jour(p.get("date")) and jour(p.get("date")) < J and (J - jour(p.get("date"))).days <= 28]
    return sum(1 for p in F if p.get("statut") == "appliquee"), len(F)


def indicateurs(P, r):
    """L'indicateur principal (recadrages, 06/12) puis les deux du 02/12 devenus contrôles, calculés par programme :
    1. recadrages d'un agent ou du MANAGER pour 100 messages, dernière semaine finie : objectif ≤ 2 ;
    2. pistes nouvelles de ce passage (le contrôle garantit source < 3 mois et jamais proposée) : objectif ≥ 3 ;
    3. pistes mises en place (statut « appliquee ») parmi celles proposées les 4 semaines d'avant ce passage : objectif ≥ 25 %."""
    J = jour(r.get("date")) or datetime.date.today()
    ids = {p.get("id") for p in r.get("pistes", [])}
    n1 = len(r.get("pistes", []))
    a, f = mises_en_place(P, J, ids)
    t2 = a / f if f else None
    R = recadrages(J)
    t0 = R[-1]["taux"] if R else None
    return [
        {"nom": "Recadrages d'un agent ou du MANAGER, pour 100 messages", "court": "Recadrages (pour 100 messages)",
         "valeur": ("%.1f" % t0).replace(".", ",") if t0 is not None else "—", "objectif": "≤ %d" % OBJECTIF_RECADRAGES,
         "ok": t0 is not None and t0 <= OBJECTIF_RECADRAGES,
         "detail": "%d sur %d messages, semaine du %s" % (R[-1]["n"], R[-1]["lus"], jour(R[-1]["semaine"]).strftime("%d/%m")) if R else "relevé illisible"},
        {"nom": "Pistes nouvelles, sources de moins de 3 mois", "court": "Pistes nouvelles", "valeur": str(n1), "objectif": "≥ 3", "ok": n1 >= 3},
        {"nom": "Pistes mises en place (4 dernières semaines)", "court": "Mises en place (4 semaines)", "valeur": "%d %%" % round(100 * t2) if t2 is not None else "—",
         "objectif": "≥ 25 %", "ok": t2 is not None and t2 >= .25, "detail": "%d sur %d" % (a, f)},
    ]


def series(f=None):
    """Les deux contrôles passage par passage, pour les bâtonnets du tableau des agents :
    [{date, nouvelles, mises_en_place (%, None sans piste des 4 semaines d'avant), detail}]."""
    P = lire(f or os.path.join(ICI, "donnees", "pistes.json"))
    out = []
    for d in sorted({p["date"][:10] for p in P if jour(p.get("date"))}):
        J = jour(d)
        L = [p for p in P if str(p.get("date"))[:10] == d]
        a, n = mises_en_place(P, J, {p.get("id") for p in L})
        out.append({"date": d, "nouvelles": len(L), "mises_en_place": round(100 * a / n) if n else None,
                    "detail": "%d sur %d" % (a, n)})
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    {"historique": lambda: historique(a[1]), "reponses": lambda: reponses(a[1], a[2]),
     "decider": lambda: decider(a[1], a[2], a[3], a[4] if len(a) > 4 else ""),
     "enregistrer": lambda: enregistrer(*a[1:5]),
     "series": lambda: print(json.dumps(series(a[1] if len(a) > 1 else None), ensure_ascii=False, indent=1)),
     "indicateurs": lambda: print(json.dumps(indicateurs(lire(a[1]), json.load(open(a[2], encoding="utf-8"))), ensure_ascii=False, indent=1))}[a[0]]()
