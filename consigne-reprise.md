Le contrôle de ton rapport de la semaine du {{DATE}} a trouvé ceci : {{MANQUE}}.

Reprends : cherche encore ce qui manque (autres recherches en termes généraux dans le cadre de sources de la consigne,
autres pages lues ; une source doit avoir moins de 3 mois, une date AAAA-MM-JJ, une adresse qui répond, et n'avoir
jamais servi à une piste de `historique.md` ; Medium et LinkedIn sont exclus), puis réécris `sortie/rapport.json` en
entier, dans la même forme, avec `lu` à jour. Garde les pistes qui étaient bonnes. S'il n'y a rien de solide, écris
moins de pistes plutôt qu'une piste faible. Ta réponse finale tient en une ligne.

## Bilan du passage (tableau des agents permanents)

Tout à la fin de ta réponse finale, ajoute une ligne à part qui commence par BILAN_JSON: suivie d'un JSON sur une seule ligne :
BILAN_JSON: {"resume": "<2 phrases simples pour Anthony>", "fait": "<ce que tu as fait, une phrase courte>", "ou": ["<où tu as cherché, avec le volume, ex. arXiv cs.MA : 14 articles du mois parcourus>"], "trouve": "<ce que tu as trouvé en une phrase, y compris « rien » et pourquoi>", "preuves": [{"texte": "<ce que le lien montre, 3 à 5 mots>", "url": "<adresse https d'une source retenue>"}], "a_trancher": [{"quoi": "<décision à prendre>", "proposition": "<ce que tu proposes>"}], "signale": [{"quoi": "<ce qui cloche>", "pourquoi": "<pourquoi tu n'as pas pu le régler>"}]}
« resume » : 2 phrases en français simple pour Anthony, ce que le passage a donné et ce qui l'attend (jamais de compteurs du type « 0 nouveauté(s) ») ; « a_trancher » : les décisions qu'il doit prendre, chacune avec ta proposition ([] si aucune) ; « signale » : ce qui cloche et que tu n'as pas pu régler ([] si rien).
« preuves » : 1 à 5 liens https vers les sources retenues ; [] si aucune ; jamais un chemin local.
Quatre lieux au plus dans "ou". Des mots simples et des chiffres réellement comptés pendant ce passage ; pas de chemin de fichier, de code ni d'identifiant technique. Anthony lit cette ligne telle quelle sur son tableau ; elle s'ajoute à ce qui est demandé plus haut, elle ne remplace aucun fichier ni rapport.
