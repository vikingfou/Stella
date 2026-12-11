# ✦ STELLA AI — Assistante IA locale d'analyse des marchés financiers

STELLA est une assistante dotée d'une personnalité féminine, joyeuse et
chaleureuse. Son intelligence fonctionne **directement sur ton PC** (moteur
local Ollama, aucune clé API obligatoire). Elle **observe** la plateforme via
des captures d'écran, **analyse** les graphiques (bougies, tendances, mèches,
unités de temps), **mémorise** ses analyses et ses conversations, s'appuie sur
une **base de connaissances boursières** intégrée (recherche documentaire RAG)
et **discute** naturellement avec son utilisateur.

Gemini et Mistral restent disponibles en **secours** optionnel, mais STELLA AI
fonctionne entièrement sans aucun fournisseur externe.

> **Philosophie du projet :** STELLA observe, analyse, réfléchit, mémorise et
> échange. **L'utilisateur garde toujours le contrôle.**

## 🛡 La règle spectatrice (non négociable)

STELLA **ne contrôle jamais** la souris, le clavier ou le moindre bouton
d'eToro. Elle n'ouvre, ne ferme et ne modifie jamais une position, un ordre,
un dépôt ou un retrait. Cette règle est **garantie par construction** : aucun
code de contrôle d'ordinateur n'existe dans ce projet. Sa seule sortie est du
texte. Toutes les opérations financières restent entre les mains de
l'utilisateur.

## Installation (Windows)

1. **Python 3.10+** : [python.org/downloads](https://www.python.org/downloads/)
   — à l'installation, coche « Add python.exe to PATH ».
2. **Ollama** (moteur IA local) : [ollama.com/download](https://ollama.com/download)
   — installe-le puis télécharge le modèle :
   ```
   ollama pull qwen2.5:7b
   ```
   (Environ 4,7 Go. Guide complet du choix du modèle : voir
   [docs/installation_locale.md](docs/installation_locale.md).)
3. Télécharge ce projet (bouton vert **Code → Download ZIP**, puis décompresse),
   ou en ligne de commande :
   ```
   git clone https://github.com/vikingfou/Stella.git
   cd Stella
   ```
4. Installe les dépendances :
   ```
   pip install -r requirements.txt
   ```
5. Lance STELLA AI :
   ```
   python stella.py
   ```

Aucune clé API n'est nécessaire en mode local : tout tourne sur ton PC, même
sans connexion internet. **Aucun de tes échanges ne quitte ton ordinateur.**

## 🧠 Moteur d'intelligence

STELLA est multi-fournisseurs. Par défaut : **STELLA AI (moteur local Ollama)**.

| Fournisseur | Clé | Coût | Quand l'utiliser |
|---|---|---|---|
| **Local — Ollama** (défaut) | Aucune | Gratuit | Par défaut : 100 % sur ton PC, aucune limite de quota |
| **Gemini** (secours) | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Palier gratuit limité | Si ton PC ne peut pas faire tourner de modèle local |
| **Mistral** (secours) | [console.mistral.ai/api-keys](https://console.mistral.ai/api-keys) | Pay-as-you-go | Si tu préfères un service en ligne |

Pour changer de fournisseur, définis la variable d'environnement
`STELLA_FOURNISSEUR` avant de lancer :

```
set STELLA_FOURNISSEUR=local
python stella.py
```

Pour changer de modèle local (voir [docs/installation_locale.md](docs/installation_locale.md)) :

```
set STELLA_MODELE_LOCAL=qwen2.5:14b
python stella.py
```

## 📚 Base de connaissances boursières

Le dossier `connaissances/` contient les fiches de STELLA : fonctionnement des
marchés, analyse technique, chandeliers japonais, supports/résistances,
tendances et retournements, volatilité et momentum, indicateurs, scalping,
gestion du risque, levier / TP / SL, NASDAQ, Bitcoin et or.

À chaque question, STELLA y cherche automatiquement les extraits pertinents
(RAG, recherche lexicale intégrée, sans service externe) et s'en sert pour
expliquer. **Ajouter une connaissance = ajouter un fichier `.md` dans le
dossier**, c'est tout. Elle distingue toujours ses connaissances générales
des informations de marché en direct et ne présente jamais une hypothèse
comme un fait vérifié.

## 📈 Données de marché locales (cTrader)

Exporte tes bougies OHLC de cTrader en CSV dans le dossier `donnees_ctrader/`
(format : `instrument_unite.csv`, ex. `nasdaq_m15.csv` — colonnes
time,open,high,low,close,volume). STELLA peut alors analyser les données
disponibles et en discuter avec toi, en **lecture seule** : elle ne passe
jamais d'ordre et ne se connecte à aucune API de trading.

## Utilisation (v2 — interface à onglets)

La fenêtre est organisée en 4 onglets :

- 💬 **Discussion** : parle librement avec STELLA (touche Entrée pour envoyer).
  Les réponses sont concises par défaut ; demande « explique en détail » pour
  une analyse approfondie.
- 📊 **Graphiques** : encadre ta zone eToro avec « 🖼 Choisir la zone », puis
  demande un avis avec « 📸 Regarde mon écran ».
- 🔔 **Alertes** : journal horodaté des alertes de surveillance, avec compteur
  sur le titre de l'onglet.
- 🎨 **Personnalisation** : couleur de fond, polices, taille, couleurs des
  textes, bannière image/GIF animé — tout est sauvegardé entre les sessions.

### Surveillance automatique (onglet Graphiques)

1. Choisis ta zone eToro avec « 🖼 Choisir la zone ».
2. Régle l'intervalle (conseillé : **120 s minimum** — le palier gratuit Gemini
   limite le nombre de requêtes).
3. Clique « ▶ Lancer la surveillance » : STELLA observe la zone régulièrement,
   vérifie l'instrument et l'unité de temps, et passe dans l'onglet Alertes
   (avec un bip) uniquement quand un changement significatif se produit.
4. Si la capture ne montre pas de graphique, elle le signale avec humour. Si
   les informations lui semblent anciennes ou insuffisantes, elle le dit.

STELLA observe et conseille **uniquement** : elle ne passe aucun ordre et ne
contrôle jamais eToro.

### Conseils pour de bonnes analyses

- Affiche clairement **l'unité de temps** (M1, M30…) sur ton graphique eToro :
  STELLA le verra et adaptera son analyse.
- STELLA te dira franchement quand une information manque ou quand la situation
  ne mérite **aucune action**. C'est voulu : elle n'est pas là pour trouver une
  opportunité à tout prix.
- Ses réponses distinguent **OBSERVATION** (ce qu'elle voit) / **HYPOTHÈSE**
  (ce qui pourrait se passer) / **INTERPRÉTATION** (sa lecture personnelle).

## Mémoire

- **Mémoire de session** : le fil de la conversation en cours, avec résumé
  automatique quand elle devient longue.
- **Mémoire durable** : préférences, souvenirs importants et résumés des
  analyses précédentes (`memoire_durable.local.json`, ignoré par git). STELLA
  s'en sert pour comparer les situations d'une observation à l'autre.
- **Session sauvegardée** : le résumé et la fin de la dernière conversation
  sont écrits sur disque — STELLA reprend la discussion sans repartir de zéro
  après fermeture et redémarrage.

## Architecture

```
stella.py            Lanceur
coeur.py             Orchestration (personnalité + vision + mémoire + connaissances + IA)
interface.py         Fenêtre tkinter v2 (4 onglets, personnalisation, surveillance)
surveillance.py      Surveillance visuelle automatique (thread, arrêt propre)
preferences.py       Préférences d'apparence sauvegardées (couleurs, police, bannière)
vision.py            Capture d'écran (mss) — lecture seule, aucun contrôle PC
analyse.py           Prompts d'analyse (honnêteté visuelle, données OHLC, comparaisons)
memoire.py           Mémoire de session + durable + souvenirs + session sauvegardée
personnalite.py      Persona STELLA + règles fondamentales
client_ia.py         Client IA multi-fournisseurs (local / Gemini / Mistral)
client_local.py      Moteur IA local (Ollama, sur le PC, sans clé API)
gestionnaire_modeles.py  Gestion des modèles locaux (lister, télécharger, changer)
base_connaissances.py    Recherche documentaire (RAG) dans la base de connaissances
connaissances/       Fiches boursières en Markdown (analyse technique, risque…)
connecteur_ctrader.py    Données OHLC locales (CSV cTrader) — lecture seule
client_mistral.py    Client Mistral (secours, STELLA_FOURNISSEUR=mistral)
config.py            Réglages + clés API (inutiles en mode local)
tests/               Tests unitaires (aucun réseau requis)
```

## Tests

```
python -m unittest discover tests -v
```

Les tests n'appellent jamais l'API ni internet : tout est simulé.

## Feuille de route

- **v1 (fait)** : chat avec personnalité, capture et analyse visuelle d'une
  zone eToro, mémoire session + durable, règle spectatrice structurelle.
- **v2 (fait)** : interface à onglets (Discussion / Graphiques / Alertes /
  Personnalisation), réponses concises (format Tendance / Observations /
  Scénarios / Conclusion), personnalisation sauvegardée (couleurs, polices,
  bannière image/GIF avec Pillow), surveillance visuelle automatique avec
  alertes en temps réel.
- **v3 — STELLA AI locale (fait)** : moteur IA 100 % local via Ollama
  (STELLA AI), gestionnaire de modèles, base de connaissances boursières
  intégrée avec recherche RAG, connecteur de données cTrader en lecture
  seule, session sauvegardée pour reprendre les conversations, souvenirs à
  long terme.
- **Plus tard** : STELLA AI Bourse (étude autonome, backtests simulés) —
  **aucune exécution d'ordre réelle ne sera jamais ajoutée sans contrôle
  utilisateur explicite** ; comparaison M1/M30 guidée, voix, plusieurs
  instruments.

## Avertissement

STELLA est un **outil d'aide à la réflexion**, pas un conseiller financier.
Les marchés sont risqués : chaque décision et chaque opération t'appartiennent.
