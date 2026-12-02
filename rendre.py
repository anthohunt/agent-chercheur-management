#!/usr/bin/env python3
"""Met en page le rapport de la semaine pour le mail du lundi 7 h (maquette validée par l'utilisateur le 02/12/2026,
format Notion, fond blanc), et écrit sur la sortie la ligne de résumé en gras (lue par le tableau des agents permanents).

  rendre.py <rapport.json> <pistes.json> <sortie.html> [--apercu] [--chemin <chemin affiché du rapport>]

Ordre : bloc « À copier dans une session », titre et sous-titre, « En bref », pistes à décider, sources lues,
indicateurs (calculés par programme : pistes.py indicateurs). Styles écrits dans chaque balise (les clients mail
comme Yahoo retirent souvent les feuilles de style) ; seule la mise en page étroite (téléphone) passe par une règle
@media, et sans elle la page reste lisible. Sans --apercu : un fragment HTML, déposé dans le rapport du matin commun.
Avec --apercu : une page complète, fond gris et ligne De / À / Objet comme dans la maquette (rien n'est envoyé).
Variables facultatives : DEST (destinataire affiché dans l'aperçu), TABLEAU_URL (lien du pied de page)."""
import datetime, html, json, os, re, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pistes import indicateurs, jour, lire, MOIS  # noqa: E402

E = html.escape
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,Menlo,Consolas,monospace"
GRIS, PALE, TEXTE, LIEN = "#787774", "#9b9a97", "#37352f", "#2383e2"
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
PASTILLE = {"vert": "background:#dbeddb;color:#1c3829", "jaune": "background:#fdecc8;color:#402c1b",
            "rouge": "background:#ffe2dd;color:#5d1715"}
CSS_ETROIT = ("<style>@media (max-width:520px){.cm-m{padding:20px 16px!important}"
              ".cm-dl td{display:block!important;width:auto!important;padding:0 0 6px!important}"
              ".cm-dl td.cm-dt{padding:4px 0 2px!important}}</style>")


def fort(t):
    """Texte échappé ; **gras** et `code` permis."""
    t = E(str(t or ""))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r'<code style="font-family:%s;font-size:14px">\1</code>' % MONO, t)


def mois_annee(d, court=False):
    x = jour(d) or jour(str(d or "") + "-01")
    return "%s %d" % ((MOIS_COURT if court else MOIS)[x.month - 1], x.year) if x else ""


def a(url, contenu):
    return '<a href="%s" style="color:%s;text-decoration:underline">%s</a>' % (E(url), LIEN, contenu)


def h2(t):
    return '<h2 style="font-family:%s;font-size:17px;font-weight:700;line-height:1.3;color:%s;margin:26px 0 10px">%s</h2>' % (SANS, TEXTE, t)


def pastille(texte, couleur):
    return '<span style="display:inline-block;font-size:12px;line-height:1.5;padding:1px 8px;border-radius:4px;margin-right:4px;%s">%s</span>' % (PASTILLE[couleur], E(texte))


def carte(p):
    s = p.get("source") or {}
    ref = ", ".join(x for x in (E(s.get("auteurs") or ""), "<i>%s</i>" % E(s.get("titre") or s.get("url", "")),
                                E(s.get("publie") or ""), E(mois_annee(s.get("date")))) if x and x != "<i></i>")
    g = p.get("gain")
    gain = ("<b>%s</b> %s" % (E(g.get("chiffre", "")), E(g.get("suite", "")))).strip() if isinstance(g, dict) else fort(g)
    lignes = [("Idée", fort(p.get("idee"))), ("Chez toi", fort(p.get("chez_toi"))),
              ("Essai sans risque", fort(p.get("essai"))), ("Gain attendu", gain)]
    dl = "".join('<tr><td class="cm-dt" width="118" style="width:118px;color:%s;padding:0 10px 6px 0;vertical-align:top;font-size:14px;line-height:1.55">%s</td>'
                 '<td style="padding:0 0 6px;vertical-align:top;font-size:14px;line-height:1.55;color:%s">%s</td></tr>' % (GRIS, E(k), TEXTE, v)
                 for k, v in lignes if v)
    eff = str(p.get("effort") or "?").strip().lower()
    r = str(p.get("risque") or "").strip()
    faible = r.lower().rstrip(".") in ("", "faible", "aucun", "aucun connu", "nul", "risque faible")
    return ('<div style="border:1px solid #e9e9e7;border-radius:8px;padding:14px 16px;margin:12px 0">'
            '<h3 style="font-family:%s;font-size:16px;font-weight:700;line-height:1.35;color:%s;margin:0 0 6px">'
            '<span style="color:%s;font-weight:500;font-size:13px;margin-right:6px">%s</span>%s</h3>'
            '<p style="font-size:13px;color:%s;margin:0 0 10px">Source : %s</p>'
            '<table class="cm-dl" role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%%">%s</table>'
            '<p style="margin:10px 0 0">%s%s</p>'
            '<div style="margin-top:10px;font-family:%s;font-size:13px;background:#f7f6f3;border-radius:4px;padding:6px 10px;color:%s">decider %s oui</div></div>'
            % (SANS, TEXTE, PALE, E(p["id"]), E(p.get("titre", "")), GRIS, a(s.get("url", ""), ref) if s.get("url") else ref, dl,
               pastille("effort " + eff, {"petit": "vert", "moyen": "jaune"}.get(eff, "rouge")),
               pastille("risque faible" if faible else r, "vert" if faible else "jaune"), MONO, TEXTE, E(p["id"])))


def liste_lu(r):
    lu = r.get("lu") or []
    publie = {(p.get("source") or {}).get("url"): (p.get("source") or {}).get("publie") for p in r.get("pistes", [])}
    out = []
    for x in [x for x in lu if x.get("retenu")]:
        q = ", ".join(v for v in (publie.get(x.get("url")) or "", mois_annee(x.get("date"), court=True)) if v)
        out.append('<li style="margin:5px 0">%s%s%s <i>Retenu.</i></li>'
                   % (a(x["url"], "<b>%s</b>" % E(x.get("titre") or x["url"])), " (%s)" % E(q) if q else "",
                      " : " + fort(str(x.get("ligne", "")).rstrip(". ")) + "." if x.get("ligne") else "."))
    ec = [x for x in lu if not x.get("retenu")]
    if ec:
        raisons = []
        for x in ec:
            k = re.sub(r"\s+", " ", str(x.get("raison") or "").strip().rstrip(".")).lower()
            if k and k not in raisons:
                raisons.append(k)
        raisons = raisons[:5]
        txt = (", ".join(raisons[:-1]) + " ou " + raisons[-1]) if len(raisons) > 1 else (raisons[0] if raisons else "")
        out.append('<li style="margin:5px 0"><b>%d %s</b>%s.</li>' % (
            len(ec), ("autres sources écartées" if len(ec) > 1 else "autre source écartée") if out else
            ("sources écartées" if len(ec) > 1 else "source écartée"), " : " + E(txt) if txt else ""))
    if not out:
        return '<p style="margin:6px 0;color:%s">Aucune source notée cette semaine.</p>' % GRIS
    return '<ul style="padding-left:18px;margin:6px 0">%s</ul>' % "".join(out)


def tableau(I):
    th = 'style="text-align:%s;font-weight:600;color:%s;font-size:12.5px;border-bottom:1px solid #e9e9e7;padding:6px 8px"'
    td = "border-bottom:1px solid #f1f1ef;padding:7px 8px;vertical-align:top;font-size:14px;color:%s" % TEXTE
    n = td + ";text-align:right;white-space:nowrap"
    h = ['<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="width:100%%;border-collapse:collapse;font-size:14px">'
         '<tr><th %s>Indicateur</th><th %s>Cette semaine</th><th %s>Objectif</th></tr>' % (th % ("left", GRIS), th % ("right", GRIS), th % ("right", GRIS))]
    for i in I:
        h.append('<tr><td style="%s">%s</td><td style="%s;font-weight:600;color:%s"%s>%s</td><td style="%s">%s</td></tr>'
                 % (td, E(i["nom"]), n, "#448361" if i["ok"] else "#d9730d",
                    ' title="%s"' % E(i["detail"]) if i.get("detail") else "", E(i["valeur"]), n, E(i["objectif"])))
    h.append("</table>")
    return "".join(h)


def main():
    args = sys.argv[1:]
    apercu = "--apercu" in args
    chemin = args[args.index("--chemin") + 1] if "--chemin" in args else None
    pos = [x for i, x in enumerate(args) if not x.startswith("--") and (i == 0 or args[i - 1] != "--chemin")]
    rf, pf, sortie = pos[:3]
    r = json.load(open(rf, encoding="utf-8"))
    P = r.get("pistes", [])
    J = jour(r.get("date")) or datetime.date.today()
    chemin = chemin or os.path.abspath(rf)
    lu = r.get("lu") or []
    n_ret = sum(1 for x in lu if x.get("retenu"))
    sujet = r.get("sujet") or "Management d'agents"

    h = []
    if apercu:
        h.append('<div style="font-size:12.5px;color:%s;border-bottom:1px solid #ededeb;padding-bottom:10px;margin-bottom:18px">'
                 '<b style="color:%s;font-weight:600">De</b> Chercheur du management · <b style="color:%s;font-weight:600">À</b> %s · '
                 '<b style="color:%s;font-weight:600">Objet</b> %s</div>' % (GRIS, TEXTE, TEXTE, E(os.environ.get("DEST") or "toi"), TEXTE, E(sujet)))
    h.append('<div style="background:#f7f6f3;border:1px solid #e9e9e7;border-radius:6px;padding:10px 12px;font-family:%s;font-size:13px;line-height:1.45;color:%s;margin-bottom:18px;word-break:break-word">'
             '<div style="font-family:%s;font-weight:600;font-size:11px;line-height:1.4;color:%s;text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px">À copier dans une session</div>'
             'Lis %s et traitons les pistes ensemble</div>' % (MONO, TEXTE, SANS, GRIS, E(chemin)))
    h.append('<h1 style="font-family:%s;font-size:24px;font-weight:700;line-height:1.25;color:%s;margin:0 0 4px">Management d\'agents : ce que la recherche apporte cette semaine</h1>' % (SANS, TEXTE))
    h.append('<p style="color:%s;font-size:13.5px;margin:0 0 18px">%s %d %s · %d source%s lue%s, %d retenue%s, %d écartée%s</p>'
             % (GRIS, JOURS[J.weekday()], J.day, MOIS[J.month - 1], len(lu), "s" if len(lu) > 1 else "", "s" if len(lu) > 1 else "",
                n_ret, "s" if n_ret > 1 else "", len(lu) - n_ret, "s" if len(lu) - n_ret > 1 else ""))
    bref = r.get("resume") or ("Aucune piste n'a passé le contrôle cette semaine." if not P else "")
    if bref:
        h.append('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="width:100%%;border-collapse:separate;background:#f6f3f9;border-radius:6px;margin:10px 0">'
                 '<tr><td width="24" style="width:24px;padding:12px 10px 12px 14px;vertical-align:top;font-size:18px;line-height:1.3">📌</td>'
                 '<td style="padding:12px 14px 12px 0;vertical-align:top;font-size:15px;line-height:1.55;color:%s"><b>En bref.</b> %s</td></tr></table>' % (TEXTE, fort(bref)))
    h.append(h2("🧭 Pistes à décider"))
    if P:
        h += [carte(p) for p in P]
    else:
        h.append('<p style="margin:6px 0;color:%s">Aucune piste cette semaine : %s.</p>' % (GRIS, E(" ; ".join(r.get("manque", [])) or "rien de solide")))
    h.append(h2("📚 Lu cette semaine"))
    h.append(liste_lu(r))
    h.append(h2("📈 Mes indicateurs"))
    h.append(tableau(indicateurs(lire(pf), r)))
    t = os.environ.get("TABLEAU_URL", "")
    h.append('<div style="margin-top:22px;font-size:12.5px;color:%s;border-top:1px solid #ededeb;padding-top:10px">Chercheur du management · chaque lundi à 7 h%s</div>'
             % (PALE, ' · <a href="%s" style="color:%s">rapport complet et historique</a>' % (E(t), PALE) if t else ""))

    corps = ('%s<div class="cm-m" style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:8px;padding:28px 28px 22px;'
             'box-shadow:0 1px 3px rgba(0,0,0,.08);font-family:%s;font-size:15px;line-height:1.55;color:%s;text-align:left">%s</div>'
             % (CSS_ETROIT, SANS, TEXTE, "\n".join(h)))
    if apercu:
        corps = ('<!doctype html>\n<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                 '<title>%s</title></head><body style="margin:0;background:#f4f4f2;padding:24px 12px">%s</body></html>' % (E(sujet), corps))
    open(sortie, "w", encoding="utf-8").write(corps)
    print(("**%d piste(s) nouvelle(s) : %s**" % (len(P), " ; ".join("%s %s" % (p["id"], p["titre"]) for p in P)))[:400] if P
          else "**Aucune piste solide cette semaine : %s**" % " ; ".join(r.get("manque", []))[:300])


if __name__ == "__main__":
    main()
