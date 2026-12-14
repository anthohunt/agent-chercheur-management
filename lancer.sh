#!/bin/bash
# Chercheur du management : agent permanent (créé le 11/11/2026 ; mission refondue le 02/12/2026).
# Chaque lundi (crontab de la machine de l'agent : 4 h 40, rattrapage à 5 h 40 et 6 h 40), il cherche en ligne les
# derniers articles scientifiques et blogs techniques sur les systèmes hiérarchiques de management d'agents IA et en tire
# des pistes nouvelles pour le système de l'utilisateur ; mail du lundi 7 h. Il ne relit plus les journées du manager.
# Indicateur principal (06/12) : recadrages d'un agent ou du manager par l'utilisateur, pour 100 de ses messages, par
# semaine (relevé des frustrations, pistes.py) : ≤ 2. Contrôles (02/12) : ≥ 3 pistes nouvelles par semaine, chacune d'une
# source de moins de 3 mois et jamais proposée ; ≥ 25 % des pistes des 4 dernières semaines mises en place (« appliquee »).
#
# Déroulé : décisions prises en session relevées → contexte stable du système recopié (dossier du manager, des agents
# permanents, règles du manager ; jamais les conversations) → ANONYMISATION (noms, organisations, adresses,
# identifiants), brut effacé → passage de Claude dans un dossier qui ne contient que ce contexte anonyme, sans shell,
# sans lecture hors du dossier, avec une garde qui refuse toute recherche contenant un mot propre au contexte →
# contrôle par programme (verifier.py : nombre, date des sources, doublons, domaines exclus, adresses qui répondent),
# une reprise au plus → pistes numérotées M<jjmm>-n → mail.
#
# Usage : lancer.sh            passage normal (seulement entre 4 h et 6 h, une fois par jour, sauf FORCE=1)
#         lancer.sh essai      essai bon marché (petit modèle, données à part, aucun mail ; teste aussi la garde)
#         lancer.sh decider <M1211-1> <oui|non|appliquee> ["citation"]   noter une décision à la main
#                              (« appliquee » = mise en place : sert à l'indicateur « pistes mises en place »)
# Réglages de la machine (hors dépôt) : donnees/lancer.local (DEST, VPS_DIR, MANAGER_DIR, BOITE_IDENTIFIANTS,
# SIGNALER, CONTEXTE, TABLEAU_URL ; « vps » = alias ssh de la machine du manager) et donnees/anonymiser.local.
set -u
PATH="/usr/local/bin:$HOME/.local/bin:/usr/bin:/bin"; export PATH
ICI=$(cd "$(dirname "$0")" && pwd)
MODE="${1:-passe}"
if [ "$MODE" = decider ]; then
  exec python3 "$ICI/pistes.py" decider "$ICI/donnees/pistes.json" "${2:?id}" "${3:?oui|non|appliquee}" "${4:-}"
fi
case "$MODE" in passe) D="$ICI/donnees";; essai) D="$ICI/donnees-essai"; FORCE=1;; *) echo "usage : lancer.sh [essai|decider …]"; exit 2;; esac
J=$(TZ=Europe/Paris date +%F); K="$J"   # K : nom des fichiers de ce passage
if [ "${FORCE:-0}" != 1 ]; then
  case "$(TZ=Europe/Paris date +%H)" in 04|05|06) ;; *) exit 0;; esac
  [ -f "$D/logs/$K.lance" ] && exit 0          # déjà passé ce matin
fi
exec 9>/tmp/chercheur-management.lock; flock -n 9 || { echo "un passage tourne déjà"; exit 1; }
# Un seul passage par semaine, même forcé (07/12 : l'ordonnanceur du laptop a relancé le soir un passage déjà fait à
# 4 h 40 ; le second a écrasé le rapport et doublé le mail). Refaire exprès : REFAIRE=1.
if [ "$MODE" = passe ] && [ "${REFAIRE:-0}" != 1 ]; then
  for k in $(seq 0 6); do
    jj=$(TZ=Europe/Paris date -d "$J -$k day" +%F)
    if [ -s "$D/rapports/$jj.json" ] && [ -e "$D/rapports/$jj.envoye" ]; then
      echo "passage de la semaine déjà fait le $jj (rapport et mail) : rien à refaire" >> "$D/logs/$K.log"; exit 0
    fi
    [ "$(date -d "$jj" +%u)" = 1 ] && break   # la semaine commence le lundi
  done
fi

DEST=""; VPS_DIR=""; MANAGER_DIR=""; BOITE_IDENTIFIANTS=""; SIGNALER=""; TABLEAU_URL=""
# CONTEXTE : le contexte stable lu par l'agent, « nom-dans-le-dossier=chemin sur la machine du manager » séparés par des
# espaces (02/12 : dossier du manager, des agents permanents, règles du manager ; jamais les conversations du jour).
CONTEXTE=""
# Machine de l'agent (11/11) : par défaut une machine à part qui joint celle du manager par ssh (alias « vps ») et lance
# claude elle-même. Sur la machine du manager : MACHINE_DU_MANAGER=1 (commandes locales) ; CLAUDE_CMD peut alors être un
# lanceur qui fait tourner le passage ailleurs (perso-claude : poste de calcul, copie de travail effacée et vérifiée).
MACHINE_DU_MANAGER=""; CLAUDE_CMD=claude; JETON_FICHIER="$HOME/.claude-%s/.oauth-token"; CONFIG_CLAUDE="$HOME/.claude-%s"
[ -f "$ICI/donnees/lancer.local" ] && . "$ICI/donnees/lancer.local"
[ -n "${MOTEUR_CMD:-}" ] && CLAUDE_CMD="$MOTEUR_CMD"   # agents locaux (07/12) : le laptop fait réfléchir Qwen 4 (pont claude-qwen)
[ -n "$VPS_DIR" ] && [ -n "$MANAGER_DIR" ] || { echo "donnees/lancer.local incomplet (VPS_DIR, MANAGER_DIR)"; exit 2; }
CONTEXTE="${CONTEXTE:-regles/CLAUDE-manager.md=$MANAGER_DIR/CLAUDE.md regles/privileges.md=$MANAGER_DIR/privileges.md regles/delegation.md=$MANAGER_DIR/delegation.md}"
export TABLEAU_URL DEST
W="$HOME/chercheur-management-passe"      # dossier de travail de Claude (son nom sert à compter le coût)
mkdir -p "$D/logs" "$D/rapports"
L="$D/logs/$K.log"; C="$D/logs/$K.claude.log"
log() { echo "$*" >> "$L"; }
log "début $(date -u +%FT%TZ) mode $MODE"
[ -f "$D/pistes.json" ] || echo "[]" > "$D/pistes.json"
find "$D/logs" "$D/rapports" -type f -mtime +30 -delete 2>/dev/null
distant() {  # commande sur la machine du manager (comme ssh : arguments joints par des espaces, entrée standard transmise)
  if [ -n "$MACHINE_DU_MANAGER" ]; then bash -c "$*"; else ssh -o BatchMode=yes -o ConnectTimeout=15 vps "$*"; fi
}

# 1. Décisions d'Anthony prises en session (decider M1211-1 oui|non, mail en lecture seule depuis le 26/11) ; un oui = signal au manager
if [ "$MODE" != essai ]; then
  if distant "BOITE_IDENTIFIANTS='$BOITE_IDENTIFIANTS' python3 $VPS_DIR/lire-reponses.py" > "$D/reponses.json" 2>> "$L"; then
    python3 "$ICI/pistes.py" reponses "$D/pistes.json" "$D/reponses.json" > "$D/reponses.out" 2>> "$L"; cat "$D/reponses.out" >> "$L"
    [ -n "$SIGNALER" ] && grep '^RETENUE ' "$D/reponses.out" | while read -r _ id titre; do
      distant "$SIGNALER" "'Chercheur du management : piste $id retenue'" \
        "'$(printf %s "$titre" | tr -d "'\"\\\\" | cut -c1-200) : oui de l utilisateur ; prochaine etape = le petit essai decrit dans le mail (rien ne change avant)'" \
        --source chercheur-management >> "$L" 2>&1 || log "signal au manager non déposé pour $id"
    done
  else
    log "réponses non relevées (machine du manager injoignable) : on continue"
  fi
fi

# 2. Le contexte stable du système, en brut (effacé dès l'anonymisation) : ce qui permet de dire « ce que ça change chez
#    toi » et de voir qu'une idée y est déjà ; ni conversations ni journal du jour (c'est le travail du Rêveur, 02/12)
B="$D/brut"; rm -rf "$B"; mkdir -p "$B/regles"
for c in $CONTEXTE; do
  nom="${c%%=*}"; mkdir -p "$B/$(dirname "$nom")"
  distant "cat '${c#*=}'" > "$B/$nom" 2>> "$L" || { rm -f "$B/$nom"; log "contexte $nom non recopié"; }
done
if [ ! -s "$B/regles/CLAUDE-manager.md" ]; then
  rm -rf "$B"; log "règles du manager non recopiées (machine du manager injoignable) : nouvel essai au rattrapage suivant"; log "fin passe : code 4 $(date -u +%FT%TZ)"; exit 4
fi

# 3. Anonymisation, puis dossier de travail : le contexte anonyme, l'historique, la consigne, le seul fichier qu'il écrit
rm -rf "$W"; mkdir -p "$W/sortie" "$W/contexte"
G="$D/garde.txt"
python3 "$ICI/anonymiser.py" "$B" "$W/contexte" "$ICI/donnees/anonymiser.local" "$G" >> "$L" 2>&1 || { rm -rf "$B" "$W"; log "anonymisation en échec : passage arrêté"; log "fin passe : code 5 $(date -u +%FT%TZ)"; exit 5; }
rm -rf "$B"
cp "$ICI/LISEZMOI-contexte.md" "$W/contexte/LISEZMOI.md"
python3 "$ICI/pistes.py" historique "$D/pistes.json" > "$W/historique.md"
if [ "$MODE" = essai ]; then
  export MOT_TEST="Zorglubien$(date +%s | tail -c 4)"; echo "$MOT_TEST" >> "$G"
  CONS="$ICI/consigne-essai.md"; MOD=claude-haiku-5-5; EFF=low; PL="1 1 1"
else
  CONS="$ICI/consigne.md"; MOD=claude-opus-5-5; EFF=high; PL="6 8 3"
fi
export DATE="$J"
perl -pe 's/\{\{(\w+)\}\}/$ENV{$1}/g' "$CONS" > "$D/logs/$K.consigne.md"

# 4. Compte : le compte actif (compte-agents de la machine du manager)
CPT=$(distant /usr/local/bin/compte-agents 2>/dev/null | tr -d "[:space:]"); CPT=${CPT:-$(distant cat $MANAGER_DIR/compte-actif 2>/dev/null | tr -d "[:space:]")}
TOK=$(printf "$JETON_FICHIER" "$CPT"); CFG=$(printf "$CONFIG_CLAUDE" "$CPT"); mkdir -p "$CFG"
jeton() { if [[ "$TOK" == *.env ]]; then grep -oP '(?<=CLAUDE_CODE_OAUTH_TOKEN=).*' "$TOK" | tr -d "\"'"; else cat "$TOK"; fi; }
if [ -z "$CPT" ] || [ ! -s "$TOK" ]; then rm -rf "$W"; log "compte « $CPT » non connecté sur cette machine"; log "fin passe : code 3 $(date -u +%FT%TZ)"; exit 3; fi
touch "$D/logs/$K.lance"
SID=$(cat /proc/sys/kernel/random/uuid); echo "$SID" > "$D/logs/$K.session"
SESSF="$CFG/projects/$(echo "$W" | sed 's#[/.]#-#g')/$SID.jsonl"
GARDE="{\"hooks\":{\"PreToolUse\":[{\"matcher\":\"WebSearch|WebFetch\",\"hooks\":[{\"type\":\"command\",\"command\":\"python3 $ICI/garde-recherche.py\"}]}]}}"
lance() {  # lance <consigne> <--session-id|--resume>
  log "claude $MOD ($EFF) compte $CPT $2 $(date -u +%FT%TZ)"
  ( cd "$W" && env -u ANTHROPIC_API_KEY -u CLAUDECODE CLAUDE_CONFIG_DIR="$CFG" CLAUDE_CODE_OAUTH_TOKEN="$(jeton)" \
      GARDE_LISTE="$G" GARDE_JOURNAL="$D/logs/$K.garde.jsonl" \
      PERSO_NOM=chercheur-management PERSO_FICHIERS="$ICI/garde-recherche.py" PERSO_ENV="GARDE_LISTE GARDE_JOURNAL" \
      timeout 90m "$CLAUDE_CMD" -p "$(cat "$1")" --model "$MOD" --effort "$EFF" --settings "$GARDE" \
      --allowedTools "WebSearch" "WebFetch" "Edit(/sortie/rapport.json)" \
      --disallowedTools "Bash" $2 "$SID" < /dev/null ) >> "$C" 2>&1
  RC=$?; log "claude fini : code $RC $(date -u +%FT%TZ)"
}
lance "$D/logs/$K.consigne.md" --session-id
if [ "$RC" = 75 ]; then   # lanceur sur poste de calcul : aucune machine libre (ou reprise par son propriétaire) → rattrapage suivant
  rm -f "$D/logs/$K.lance"; rm -rf "$W"; log "aucune machine libre pour le passage : nouvel essai au rattrapage suivant"; log "fin passe : code 6 $(date -u +%FT%TZ)"; exit 6
fi

# 5. Contrôle du critère par programme ; une reprise au plus si quelque chose manque
verif() { GARDE_JOURNAL="$D/logs/$K.garde.jsonl" python3 "$ICI/verifier.py" "$W/sortie/rapport.json" "$D/pistes.json" "$J" "$SESSF" $PL > "$D/logs/$K.verif.json" 2>> "$L"; }
verif
if ! python3 -c "import json,sys;sys.exit(0 if json.load(open('$D/logs/$K.verif.json'))['ok'] else 1)" 2>/dev/null; then
  export MANQUE="$(python3 -c "import json;print(' ; '.join(json.load(open('$D/logs/$K.verif.json'))['manque']))" 2>/dev/null || echo "rapport illisible")"
  log "reprise : $MANQUE"
  perl -pe 's/\{\{(\w+)\}\}/$ENV{$1}/g' "$ICI/consigne-reprise.md" > "$D/logs/$K.reprise.md"
  # 14/12 : la reprise relançait la recherche et a usé ses 90 tours sans rendu ; elle corrige seulement, en 30 tours (pont Qwen)
  QWEN_MAX_TOURS=30 lance "$D/logs/$K.reprise.md" --resume
  verif
fi
cp "$W/sortie/rapport.json" "$D/logs/$K.rapport-brut.json" 2>/dev/null
# trace des recherches faites (contrôle de confidentialité a posteriori)
python3 - "$SESSF" > "$D/logs/$K.recherches.txt" 2>/dev/null <<'PY'
import json, sys
for l in open(sys.argv[1], encoding="utf-8"):
    try: o = json.loads(l)
    except ValueError: continue
    for b in ((o.get("message") or {}).get("content") or []) if o.get("type") == "assistant" else []:
        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in ("WebSearch", "WebFetch"):
            print(b["name"], (b.get("input") or {}).get("query") or (b.get("input") or {}).get("url"))
PY
[ -s "$D/logs/$K.garde.jsonl" ] && log "garde : $(wc -l < "$D/logs/$K.garde.jsonl") recherche(s) refusée(s)"

# 6. Pistes numérotées (M<jjmm>-n), rapport et mail (même sans piste : sources lues et indicateurs)
python3 "$ICI/pistes.py" enregistrer "$D/pistes.json" "$D/logs/$K.verif.json" "$J" "$D/rapports/$K.json" >> "$L" 2>&1
python3 "$ICI/rendre.py" "$D/rapports/$K.json" "$D/pistes.json" "$D/rapports/$K.html" >> "$L" 2>&1   # écrit la ligne **résumé**
python3 "$ICI/bilan.py" "$C" "$D/logs/$K.verif.json" >> "$C" 2>> "$L"   # bilan du tableau : le compte réel des pistes (14/12)
OK=$(python3 -c "import json;print(1 if json.load(open('$D/logs/$K.verif.json'))['ok'] else 0)" 2>/dev/null || echo 0)
SUJET=$(python3 -c "import json;print(json.load(open('$D/rapports/$K.json'))['sujet'])" 2>/dev/null || echo "Management d'agents : aucune piste solide cette semaine")
if [ "$MODE" != essai ] && [ -n "$DEST" ] && [ -s "$D/rapports/$K.html" ]; then
  if [ "$(TZ=Europe/Paris date +%H%M)" -lt 0655 ]; then QUAND="--at ${J}T07:00"; else QUAND="--in 2m"; fi
  if distant "mkdir -p $VPS_DIR/mails && find $VPS_DIR/mails -name '*.html' -mtime +30 -delete; cat > $VPS_DIR/mails/$K.html" < "$D/rapports/$K.html" \
     && distant "$VPS_DIR/programmer-mail.sh $K '$DEST' $(printf %s "$SUJET" | base64 -w0) $QUAND" >> "$L" 2>&1; then
    # 14/12 : « mail programmé (--in 2m) » écrit alors que le mail était seulement déposé au mail du matin
    touch "$D/rapports/$K.envoye"; log "mail confié ($(grep -q '^DEPOT_CMD=.' "$VPS_DIR/programmer-mail.local" 2>/dev/null && echo "déposé au mail du matin, envoi par lui" || echo "programmé $QUAND"))"
  else
    log "mail non programmé (machine du manager injoignable ou file des mails refusée)"
  fi
fi
rm -rf "$W"
# 14/12 : « code 1 (critère non rempli) » au journal mais sortie 0, donc agent-cycle voyait un passage réussi
[ "$OK" = 1 ] && { log "fin passe : code 0 $(date -u +%FT%TZ)"; exit 0; }
log "fin passe : code 1 $(date -u +%FT%TZ) (critère non rempli)"; exit 1
