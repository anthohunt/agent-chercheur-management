# Le contexte : ce qu'il y a ici et à quoi il sert

Tout est anonymisé avant que tu le lises : « l'utilisateur » est la personne pour qui tout le système travaille ;
[personne], [proche], [collègue], [nom] remplacent des personnes ; [employeur], [entreprise partenaire], [ville]... des
organisations et des lieux ; [lien], [domaine], [adresse mail], [adresse IP], [id], [poste], [serveur] des adresses et
des identifiants. Ne cherche jamais à retrouver ce qu'ils cachent.

Ces fichiers décrivent le système tel qu'il est, pas ce qui s'est passé cette semaine. Ils te servent à deux choses :
dire ce qu'une idée lue en ligne changerait concrètement ici (« chez toi »), et vérifier qu'elle n'y est pas déjà.

- `manager.md` : le dossier du manager (son rôle, son rythme, ce qu'il pilote, ce qui attend l'utilisateur).
- `agents-permanents.md` : les agents qui tournent seuls (cron), leur tableau, leur vérificateur, leurs rapports.
- `regles/CLAUDE-manager.md` : comment le manager travaille aujourd'hui (tour des sessions, signaux, délégation,
  comptes et quota, pilotage de la flotte). Ses sections datées sont des décisions de l'utilisateur, dont les pistes
  déjà adoptées.
- `regles/privileges.md` et `regles/delegation.md` : ce que le manager a le droit de faire seul, et le niveau de
  délégation de chaque type de décision.

Le vocabulaire : une « session » est une conversation Claude Code qui travaille sur un projet ; un « agent » est une
session ou un programme lancé pour une tâche ; un « sous-manager » pilote une partie de la flotte pour le manager ; le
« tour des sessions » est le contrôle périodique du manager ; le « compte actif » est l'abonnement Claude qui travaille.
