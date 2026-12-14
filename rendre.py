#!/usr/bin/env python3
"""Met en page le rapport de la semaine pour le mail du lundi 7 h (maquette validée par l'utilisateur le 02/12/2026,
resserrée le même jour : streamline), et écrit sur la sortie la ligne de résumé en gras (lue par le tableau des agents).

  rendre.py <rapport.json> <pistes.json> <sortie.html> [--apercu] [--chemin <chemin du rapport>]

Ordre : phrase à coller dans une session (s'il y a des pistes), titre et date, pistes (idée + chez toi en un
paragraphe, essai et gain en une ligne chacun, effort, risque et source en pied de carte), une ligne pour les
sources écartées (les retenues sont déjà dans les pistes), les indicateurs (pistes.py indicateurs : recadrages, puis les deux contrôles). « En bref »
seulement quand il n'y a aucune piste (sinon il redit les pistes). Styles écrits dans chaque balise (les clients
mail retirent souvent les feuilles de style). Sans --apercu : un fragment HTML, déposé dans le rapport du matin
commun. Avec --apercu : une page complète, fond gris et ligne De / À / Objet (rien n'est envoyé).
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
CSS_ETROIT = "<style>@media (max-width:520px){.cm-m{padding:20px 16px!important}.cm-c{padding:12px 13px!important}}</style>"
LIGNE = "font-size:14px;line-height:1.5;color:%s" % TEXTE


def fort(t):
    """Texte échappé ; **gras** et `code` permis."""
    t = E(str(t or ""))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r'<code style="font-family:%s;font-size:13px">\1</code>' % MONO, t)


def phrase1(t):
    """La première phrase seulement (l'idée tient en une phrase)."""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    m = re.match(r"(.+?[.!?])(\s+[A-ZÀ-Ý«]|$)", t)
    return m.group(1) if m else t


def mois_annee(d, court=False):
    x = jour(d) or jour(str(d or "") + "-01")
    return "%s %d" % ((MOIS_COURT if court else MOIS)[x.month - 1], x.year) if x else ""


def a(url, contenu, couleur=LIEN):
    return '<a href="%s" style="color:%s;text-decoration:none">%s</a>' % (E(url), couleur, contenu)


def h2(t):
    return '<h2 style="font-family:%s;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;line-height:1.3;color:%s;margin:24px 0 8px">%s</h2>' % (SANS, GRIS, t)


def pastille(texte, couleur):
    return '<span style="display:inline-block;font-size:12px;line-height:1.5;padding:1px 8px;border-radius:4px;margin:0 4px 4px 0;%s">%s</span>' % (PASTILLE[couleur], E(texte))


def carte(p):
    s = p.get("source") or {}
    qui = s.get("auteurs") or s.get("publie") or urlsplit(s.get("url", "")).netloc
    ref = " · ".join(x for x in (E(qui), E(mois_annee(s.get("date"), court=True)).replace(" ", "&nbsp;")) if x)
    if s.get("url"):
        ref = a(s["url"], ref + "&nbsp;↗", GRIS)
    g = p.get("gain")
    gain = ("<b>%s</b> %s" % (E(g.get("chiffre", "")), E(g.get("suite", "")))).strip() if isinstance(g, dict) else fort(g)
    chez = str(p.get("chez_toi") or "").strip()
    idee = fort(phrase1(p.get("idee"))) + (' <span style="color:%s">Chez toi :</span> %s' % (GRIS, fort(chez[:1].lower() + chez[1:] if chez[:2] != chez[:2].upper() else chez)) if chez else "")
    lignes = [("Mesuré", fort(s.get("mesure"))), ("Essai", fort(p.get("essai"))), ("Gain", gain)]   # 14/12 : ce que la source a mesuré
    dl = "".join('<tr><td width="52" style="width:52px;color:%s;padding:0 8px 4px 0;vertical-align:top;font-size:13px;line-height:1.55">%s</td>'
                 '<td style="padding:0 0 4px;vertical-align:top;%s">%s</td></tr>' % (GRIS, E(k), LIGNE, v) for k, v in lignes if v)
    eff = str(p.get("effort") or "?").strip().lower()
    r = str(p.get("risque") or "").strip()
    faible = r.lower().rstrip(".") in ("", "faible", "aucun", "aucun connu", "nul", "risque faible")
    return ('<div class="cm-c" style="border:1px solid #e9e9e7;border-radius:8px;padding:14px 16px;margin:10px 0">'
            '<div style="font-size:12px;color:%s;margin:0 0 2px;letter-spacing:.02em">%s</div>'
            '<h3 style="font-family:%s;font-size:16px;font-weight:700;line-height:1.35;color:%s;margin:0 0 8px">%s</h3>'
            '<p style="margin:0 0 10px;%s">%s</p>'
            '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:100%%">%s</table>'
            '<div style="margin-top:8px;font-size:12.5px;color:%s">%s%s %s</div></div>'
            % (PALE, E(p["id"]), SANS, TEXTE, E(p.get("titre", "")), LIGNE, idee, dl, GRIS,
               pastille("effort " + eff, {"petit": "vert", "moyen": "jaune"}.get(eff, "rouge")),
               pastille("risque faible" if faible else r, "vert" if faible else "jaune"), ref))


def ligne_lu(r):
    """Les sources retenues sont dans les pistes : ici, une ligne pour le compte et les raisons des écartées."""
    lu = r.get("lu") or []
    ec = [x for x in lu if not x.get("retenu")]
    if not lu:
        return ""
    raisons = []
    for x in ec:
        k = re.sub(r"\s+", " ", str(x.get("raison") or "").strip().rstrip(".")).lower()
        if k and k not in raisons:
            raisons.append(k)
    txt = ", ".join(raisons[:4]) + ("…" if len(raisons) > 4 else "")
    return ('<p style="margin:14px 0 0;font-size:13.5px;line-height:1.5;color:%s">📚 <b style="color:%s">%d source%s lue%s</b>'
            '%s</p>' % (GRIS, TEXTE, len(lu), "s" if len(lu) > 1 else "", "s" if len(lu) > 1 else "",
                        (" · %d écartée%s : %s" % (len(ec), "s" if len(ec) > 1 else "", E(txt))) if ec else ""))


def tableau(I):
    td = "border-bottom:1px solid #f1f1ef;padding:7px 0;vertical-align:top;font-size:14px;color:%s" % TEXTE
    h = ['<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="width:100%%;border-collapse:collapse">']
    for i in I:
        h.append('<tr><td style="%s">%s</td><td style="%s;text-align:right;white-space:nowrap"%s><b style="color:%s">%s</b>'
                 ' <span style="color:%s;font-size:12.5px">/ %s</span></td></tr>'
                 % (td, E(i.get("court") or i["nom"]), td, ' title="%s"' % E(i["detail"]) if i.get("detail") else "",
                    "#448361" if i["ok"] else "#d9730d", E(i["valeur"]), PALE, E(i["objectif"])))
    h.append("</table>")
    return "".join(h)


def main():
    args = sys.argv[1:]
    apercu = "--apercu" in args
    pos = [x for i, x in enumerate(args) if not x.startswith("--") and (i == 0 or args[i - 1] != "--chemin")]
    rf, pf, sortie = pos[:3]
    r = json.load(open(rf, encoding="utf-8"))
    P = r.get("pistes", [])
    J = jour(r.get("date")) or datetime.date.today()
    sujet = r.get("sujet") or "Management d'agents"

    h = []
    if apercu:
        h.append('<div style="font-size:12.5px;color:%s;border-bottom:1px solid #ededeb;padding-bottom:10px;margin-bottom:18px">'
                 '<b style="color:%s;font-weight:600">De</b> Chercheur du management · <b style="color:%s;font-weight:600">À</b> %s · '
                 '<b style="color:%s;font-weight:600">Objet</b> %s</div>' % (GRIS, TEXTE, TEXTE, E(os.environ.get("DEST") or "toi"), TEXTE, E(sujet)))
    if P:   # la phrase à coller : les décisions se prennent en session (26/11)
        ids = [p["id"] for p in P]
        h.append('<div style="background:#f7f6f3;border:1px solid #e9e9e7;border-radius:6px;padding:9px 12px;font-family:%s;font-size:13px;line-height:1.45;color:%s;margin-bottom:18px;word-break:break-word">'
                 '<div style="font-family:%s;font-weight:600;font-size:11px;line-height:1.4;color:%s;text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px">À coller dans une session</div>'
                 'Traitons les pistes %s du chercheur du management</div>'
                 % (MONO, TEXTE, SANS, GRIS, E(", ".join(ids[:-1]) + " et " + ids[-1] if len(ids) > 1 else ids[0])))
    h.append('<h1 style="font-family:%s;font-size:24px;font-weight:700;line-height:1.25;color:%s;margin:0 0 2px">Management d\'agents</h1>' % (SANS, TEXTE))
    h.append('<p style="color:%s;font-size:13.5px;margin:0 0 6px">%s %d %s</p>' % (GRIS, JOURS[J.weekday()], J.day, MOIS[J.month - 1]))
    if P:
        h += [carte(p) for p in P]
    else:
        bref = r.get("resume") or "Aucune piste solide : %s." % (" ; ".join(r.get("manque", [])) or "rien de nouveau")
        h.append('<p style="margin:12px 0;%s">%s</p>' % (LIGNE, fort(bref)))
    h.append(ligne_lu(r))
    h.append(h2("Indicateurs"))
    h.append(tableau(indicateurs(lire(pf), r)))
    t = os.environ.get("TABLEAU_URL", "")
    if t:
        h.append('<div style="margin-top:20px;font-size:12.5px;border-top:1px solid #ededeb;padding-top:10px">%s</div>' % a(t, "Historique des pistes ↗", PALE))

    corps = ('%s<div class="cm-m" style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:8px;padding:26px 26px 20px;'
             'box-shadow:0 1px 3px rgba(0,0,0,.08);font-family:%s;font-size:15px;line-height:1.55;color:%s;text-align:left">%s</div>'
             % (CSS_ETROIT, SANS, TEXTE, "\n".join(x for x in h if x)))
    if apercu:
        corps = ('<!doctype html>\n<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                 '<title>%s</title></head><body style="margin:0;background:#f4f4f2;padding:24px 12px">%s</body></html>' % (E(sujet), corps))
    open(sortie, "w", encoding="utf-8").write(corps)
    print(("**%d piste(s) nouvelle(s) : %s**" % (len(P), " ; ".join("%s %s" % (p["id"], p["titre"]) for p in P)))[:400] if P
          else "**Aucune piste solide cette semaine : %s**" % " ; ".join(r.get("manque", []))[:300])


if __name__ == "__main__":
    main()
