#!/usr/bin/env python3
"""Dernière ligne BILAN_JSON du journal (lue par le tableau des agents permanents), refaite d'après le contrôle.
14/12/2026 : le bilan de l'agent annonçait « cinq pistes » quand le contrôle en gardait 4. On garde son résumé et ses
lieux de recherche ; le compte, les titres et les liens viennent des pistes gardées ; un contrôle non rempli est signalé.
usage : bilan.py <journal claude> <verif.json>   (écrit la ligne sur la sortie)"""
import json, re, sys

b = {}
for m in re.findall(r"BILAN_JSON:\s*(\{.*\})", open(sys.argv[1], encoding="utf-8").read()):
    try:
        b = json.loads(m)
    except ValueError:
        pass
v = json.load(open(sys.argv[2], encoding="utf-8"))
g = v.get("valides") or []
b["trouve"] = "%d piste(s) gardée(s) au contrôle%s" % (len(g), " : " + " ; ".join(x["titre"] for x in g) if g else "")
b["preuves"] = [{"texte": x["titre"][:40], "url": x["source"]["url"]} for x in g][:5]
if not v.get("ok"):
    b["signale"] = (b.get("signale") or []) + [{"quoi": "Contrôle du rapport non rempli",
                                                "pourquoi": " ; ".join(v.get("manque") or [])[:300]}]
print("BILAN_JSON: " + json.dumps(b, ensure_ascii=False))
