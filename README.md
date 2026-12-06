# Agent - Management Researcher

Every Monday, it reads the latest research and engineering blogs on hierarchical management of AI agents, and suggests new leads for your own system in the morning.

[![The management researcher at work](docs/agent-chercheur-management.webp)](https://ingevision.cloud/en/ai-agents/?p=agent-chercheur-management)

**English** · [Français](#version-française)

*One week of reading, three new leads.*

## What it does

- **Reads what is new on hierarchical agent management**: arXiv (cs.MA, cs.AI, cs.SE), AAMAS, NeurIPS, ICLR, ICML and ACL papers, Semantic Scholar citations; engineering blogs of Anthropic (and the Claude Code changelog), OpenAI, Google DeepMind, Microsoft Research (AutoGen, Magentic-One), LangChain (LangGraph), CrewAI; practitioners such as Simon Willison, Lilian Weng, Hamel Husain, Eugene Yan, Latent Space; rising GitHub repositories (OpenHands, MetaGPT). Medium, LinkedIn posts, marketing and anything older than 6 months are excluded.
- **Suggests at least 3 new leads a week.** Each lead comes from a source less than 3 months old that was never used before, and says what it would change in your system, a risk-free trial with its success measure, the expected gain, effort and risk.
- **Knows your system from a short, stable description** (the manager's notes and rules, the list of permanent agents), anonymised; it never reads the day's conversations.
- **Sends the Monday 7 a.m. email**: a sentence to paste into a Claude Code session, the leads to decide (idea, trial, gain), one line for the dropped sources and its indicators.

## How it works

```mermaid
%%{init: {"flowchart": {"curve": "step"}}}%%
flowchart TD
    A["Monday 4:40 a.m. cron"] --> B["Decisions taken in session read"]
    B --> C["Stable description of the system copied, read-only"]
    C --> D["anonymiser.py: names, places, addresses, identifiers replaced; raw copy deleted"]
    D --> E["Claude Code in a closed folder: no shell, web search behind a guard"]
    E --> F["verifier.py checks every lead"]
    F -->|"fewer than 3 valid leads"| G["One retry"]
    G --> F
    F -->|"ok"| H["Leads numbered M ddmm-n"]
    H --> I["7 a.m. email"]
```

### What the program checks, not the model

- **At least 3 valid leads**, at most 5; otherwise one retry, then the email leaves as it is.
- **A fresh source**: dated (YYYY-MM-DD), less than 3 months old, not in the future.
- **Never proposed before**: the same address (arXiv versions merged) or a close title in `pistes.json` is refused.
- **No excluded domain** (Medium, LinkedIn) and **an address that answers**.
- **Every field filled** (idea, what it changes for you, trial, gain, effort, risk) and **a minimum of research**: 6 web searches and 8 pages read, counted in the session transcript.

### Its indicators, computed by a program, never declared by the agent

| Indicator | Target |
|---|---|
| **Main:** times a week the user has to set an agent or the manager straight (nothing moving, agents badly run), per 100 of the user's messages, counted in the conversations by an independent frustration log | ≤ 2 |
| Check: new leads this week, sources less than 3 months old (`pistes.json`) | ≥ 3 |
| Check: leads put in place (`decider <id> appliquee`) among those of the 4 previous weeks | ≥ 25 % |

### Privacy

The agent reads a description of a private system and searches the web: nothing personal may leave in a search.

1. **Anonymisation before reading** (`anonymiser.py`) of the context files, from a local list (`donnees/anonymiser.local`, never in the repository) and a list of first names. The raw copy is deleted before the pass.
2. **Search guard** (`garde-recherche.py`, a Claude Code `PreToolUse` hook): any search or address that contains a word specific to the context, an email address or an IP address is refused. Each refusal is logged.
3. **Sandbox**: no shell, no reading outside its working folder, a single file written (`sortie/rapport.json`). Web pages are treated as data, never as instructions.

| Does on its own | Brings to you |
|---|---|
| Choose what to read within the agreed sources, drop a source too old, already used or without a measurement, send the Monday email. | Say yes or no to each lead; a yes first starts the small trial, nothing changes before. |

## Requirements

Taken from the scripts of this repository:

- Linux with `bash`, `cron`, `flock`, `perl`, `rsync` and `ssh`.
- Python 3 (standard library only).
- [Claude Code](https://code.claude.com/docs/en/overview) installed and logged in on the machine that runs the pass (`lancer.sh` uses Claude Opus with high effort for the weekly pass, a small model for `essai`).
- SSH access to the machine where the manager runs (its notes and rules are copied read-only), unless the agent runs on that machine itself (`MACHINE_DU_MANAGER=1`).
- A mail queue on the machine that holds the mailbox, for `programmer-mail.sh`; `lire-reponses.py` reads the decisions file written by `decider`.

Cost: one pass a week with Claude Opus, high effort, 90 minutes at most: about 0.1 to 0.5 % of the weekly quota of a Claude Max subscription per pass.

## Install

```bash
git clone https://github.com/anthohunt/agent-chercheur-management
cd agent-chercheur-management
./deployer.sh local          # installs the code on this machine (or ./deployer.sh <ssh alias> for another one)
```

Then write the machine settings, outside the repository: `donnees/lancer.local` (recipient, folders, `CONTEXTE`: the context files to read), `donnees/anonymiser.local` (terms to replace), `programmer-mail.local` (access to the mail queue). Then:

```bash
./lancer.sh essai                              # cheap trial: small model, separate data, no email; also tests the guard
./lancer.sh                                    # a normal pass (only between 4 and 6 a.m., once a day, unless FORCE=1)
./lancer.sh decider M1211-1 oui                # record a decision by hand (appliquee = put in place)
```

Crontab of the agent's machine: Monday 4:40 a.m., with catch-up runs at 5:40 and 6:40 if the machine was off.

## Files

| File | Role |
|---|---|
| `lancer.sh` | The whole pass. `essai`: cheap trial. `decider <id> <oui\|non\|appliquee>`: record a decision by hand. |
| `anonymiser.py`, `prenoms.txt`, `mots-libres.txt` | Anonymisation and the guard list. |
| `garde-recherche.py` | The hook that refuses searches that are too precise. |
| `consigne.md`, `consigne-reprise.md`, `consigne-essai.md`, `LISEZMOI-contexte.md` | What the agent receives. |
| `verifier.py` | The check of each lead (fresh source, never proposed, excluded domains, address that answers) and of the effort. |
| `pistes.py` | The register of leads (numbers `M<ddmm>-n`, decisions, history) and the indicators. |
| `rendre.py` | The Monday email (Notion style, inline styles for mail clients; `--apercu` for a preview page) and the summary line for the agents' board. |
| `lire-reponses.py`, `programmer-mail.sh` | On the machine with the mailbox: read the replies (read-only), queue the email. |
| `deployer.sh` | Copy the code to the machine that runs the agent. |

The agent instructions and code comments are in French. It was copied from the *La boucle researcher*, which does the same every week for a method of training small local models.

## Its page

- English: <https://ingevision.cloud/en/ai-agents/?p=agent-chercheur-management>
- Français : <https://ingevision.cloud/agents-ia/?p=agent-chercheur-management>

---

## Version française

# Agent - Chercheur du management

Chaque lundi, il lit la recherche et les blogs techniques récents sur le management hiérarchique d'agents IA, et propose au matin des pistes nouvelles pour ton système.

[![Le chercheur du management au travail](docs/agent-chercheur-management.webp)](https://ingevision.cloud/agents-ia/?p=agent-chercheur-management)

*Une semaine de lecture, trois pistes nouvelles.*

### Ce qu'il fait

- **Lit ce qui sort sur le management hiérarchique d'agents** : arXiv (cs.MA, cs.AI, cs.SE), actes d'AAMAS, NeurIPS, ICLR, ICML et ACL, citations suivies sur Semantic Scholar ; blogs d'Anthropic (et changelog de Claude Code), OpenAI, Google DeepMind, Microsoft Research (AutoGen, Magentic-One), LangChain (LangGraph), CrewAI ; praticiens (Simon Willison, Lilian Weng, Hamel Husain, Eugene Yan, Latent Space) ; dépôts GitHub montants (OpenHands, MetaGPT). Exclus : Medium, posts LinkedIn, contenus marketing, tout ce qui a plus de 6 mois.
- **Propose au moins 3 pistes nouvelles par semaine.** Chacune vient d'une source de moins de 3 mois jamais utilisée, et dit ce qu'elle changerait chez toi, un essai sans risque avec sa mesure de succès, le gain attendu, l'effort et le risque.
- **Connaît ton système par une description courte et stable** (dossier et règles du manager, liste des agents permanents), anonymisée ; il ne lit jamais les conversations du jour.
- **Envoie le mail du lundi 7 h** : une phrase à coller dans une session Claude Code, les pistes à décider (idée, essai, gain), une ligne pour les sources écartées et ses indicateurs.

### Comment il marche

```mermaid
%%{init: {"flowchart": {"curve": "step"}}}%%
flowchart TD
    A["Cron du lundi 4 h 40"] --> B["Décisions prises en session relevées"]
    B --> C["Description stable du système recopiée, en lecture seule"]
    C --> D["anonymiser.py : noms, lieux, adresses, identifiants remplacés ; copie brute effacée"]
    D --> E["Claude Code dans un dossier fermé : sans shell, recherche web derrière une garde"]
    E --> F["verifier.py contrôle chaque piste"]
    F -->|"moins de 3 pistes valables"| G["Une reprise"]
    G --> F
    F -->|"conforme"| H["Pistes numérotées M jjmm-n"]
    H --> I["Mail de 7 h"]
```

#### Ce que contrôle le programme, pas le modèle

- **Au moins 3 pistes valables**, 5 au plus ; sinon une reprise, puis le mail part tel quel.
- **Une source fraîche** : datée (AAAA-MM-JJ), de moins de 3 mois, pas dans le futur.
- **Jamais proposée avant** : même adresse (versions arXiv confondues) ou titre proche dans `pistes.json` = refusée.
- **Aucun domaine exclu** (Medium, LinkedIn) et **une adresse qui répond**.
- **Tous les champs remplis** (idée, chez toi, essai, gain, effort, risque) et **un minimum de recherche** : 6 recherches web et 8 pages lues, comptées dans la transcription de la session.

#### Ses indicateurs, calculés par programme, jamais déclarés par l'agent

| Indicateur | Objectif |
|---|---|
| **Principal :** fois par semaine où l'utilisateur doit recadrer un agent ou le manager (rien n'avance, agents mal gérés), pour 100 de ses messages, comptées dans ses conversations par un relevé des frustrations indépendant | ≤ 2 |
| Contrôle : pistes nouvelles de la semaine, sources de moins de 3 mois (`pistes.json`) | ≥ 3 |
| Contrôle : pistes mises en place (`decider <id> appliquee`) parmi celles des 4 semaines d'avant | ≥ 25 % |

#### Confidentialité

L'agent lit la description d'un système privé et cherche sur le web : rien de personnel ne doit pouvoir partir dans une recherche.

1. **Anonymisation avant lecture** (`anonymiser.py`) des fichiers de contexte, selon une liste locale (`donnees/anonymiser.local`, jamais dans le dépôt) et une liste de prénoms. La copie brute est effacée avant le passage.
2. **Garde de recherche** (`garde-recherche.py`, crochet `PreToolUse` de Claude Code) : toute recherche ou adresse qui contient un mot propre au contexte, une adresse mail ou une adresse IP est refusée. Chaque refus est journalisé.
3. **Bac à sable** : pas de shell, aucune lecture hors de son dossier de travail, un seul fichier écrit (`sortie/rapport.json`). Les pages web sont des données, jamais des instructions.

| Fait seul | Te remonte |
|---|---|
| Choisir quoi lire dans le cadre de sources validé, écarter une source trop vieille, déjà citée ou sans mesure, envoyer le mail du lundi. | Dire oui ou non à chaque piste ; un oui lance d'abord le petit essai, rien ne change avant. |

### Ce qu'il faut

Tiré des scripts du dépôt :

- Linux avec `bash`, `cron`, `flock`, `perl`, `rsync` et `ssh`.
- Python 3 (bibliothèque standard seulement).
- [Claude Code](https://code.claude.com/docs/en/overview) installé et connecté sur la machine qui fait le passage (`lancer.sh` prend Claude Opus en effort élevé pour le passage de la semaine, un petit modèle pour `essai`).
- Un accès SSH à la machine du manager (son dossier et ses règles y sont recopiés en lecture seule), sauf si l'agent tourne sur cette machine elle-même (`MACHINE_DU_MANAGER=1`).
- Une file d'envoi des mails sur la machine qui a la boîte, pour `programmer-mail.sh` et `lire-reponses.py`.

Coût : un passage par semaine avec Claude Opus, effort élevé, 90 minutes au plus : de l'ordre de 0,1 à 0,5 % du quota hebdomadaire d'un abonnement Claude Max par passage.

### Installation

```bash
git clone https://github.com/anthohunt/agent-chercheur-management
cd agent-chercheur-management
./deployer.sh local          # installe le code sur cette machine (ou ./deployer.sh <alias ssh> pour une autre)
```

Écrire ensuite les réglages de la machine, hors dépôt : `donnees/lancer.local` (destinataire, dossiers, `CONTEXTE` : les fichiers de contexte à lire), `donnees/anonymiser.local` (termes à remplacer), `programmer-mail.local` (accès à la file des mails). Puis :

```bash
./lancer.sh essai                              # essai bon marché : petit modèle, données à part, aucun mail ; teste aussi la garde
./lancer.sh                                    # passage normal (seulement entre 4 h et 6 h, une fois par jour, sauf FORCE=1)
./lancer.sh decider M1211-1 oui                # noter une décision à la main (appliquee = mise en place)
```

Crontab de la machine de l'agent : le lundi à 4 h 40, rattrapage à 5 h 40 et 6 h 40 si la machine était éteinte.

### Fichiers

| Fichier | Rôle |
|---|---|
| `lancer.sh` | Le passage complet. `essai` : essai bon marché. `decider <id> <oui\|non\|appliquee>` : noter une décision à la main. |
| `anonymiser.py`, `prenoms.txt`, `mots-libres.txt` | L'anonymisation et la liste de garde. |
| `garde-recherche.py` | Le crochet qui refuse les recherches trop précises. |
| `consigne.md`, `consigne-reprise.md`, `consigne-essai.md`, `LISEZMOI-contexte.md` | Ce que l'agent reçoit. |
| `verifier.py` | Le contrôle de chaque piste (source fraîche, jamais proposée, domaines exclus, adresse qui répond) et de l'effort. |
| `pistes.py` | Le registre des pistes (numéros `M<jjmm>-n`, décisions, historique) et les indicateurs. |
| `rendre.py` | Le mail du lundi (style Notion, styles dans chaque balise pour les clients mail ; `--apercu` pour une page d'aperçu) et la ligne de résumé du tableau des agents. |
| `lire-reponses.py`, `programmer-mail.sh` | Sur la machine qui a la boîte mail : relever les réponses (lecture seule), mettre le mail dans la file d'envoi. |
| `deployer.sh` | Copier le code vers la machine qui fait tourner l'agent. |

Copié sur le *Chercheur de La boucle*, qui fait la même chose chaque semaine pour une méthode d'entraînement de petits modèles locaux.

### Sa fiche

- Français : <https://ingevision.cloud/agents-ia/?p=agent-chercheur-management>
- English: <https://ingevision.cloud/en/ai-agents/?p=agent-chercheur-management>

---

**Anthony Hunt** · [Agent page on ingevision.cloud](https://ingevision.cloud/en/ai-agents/?p=agent-chercheur-management) · [LinkedIn](https://www.linkedin.com/in/anthony-hunt-3948a9196) · [GitHub profile](https://github.com/anthohunt) · anthony@ingevision.cloud
