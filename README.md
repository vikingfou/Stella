# ✦ STELLA — Assistante intelligente d'analyse des marchés financiers

STELLA est une assistante dotée d'une personnalité féminine, joyeuse et
chaleureuse. Elle **observe** la plateforme eToro via des captures d'écran,
**analyse** les graphiques (bougies, tendances, mèches, unités de temps),
**mémorise** ses analyses précédentes et **discute** naturellement avec son
utilisateur grâce à l'API Mistral.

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
2. Télécharge ce projet (bouton vert **Code → Download ZIP**, puis décompresse),
   ou en ligne de commande :
   ```
   git clone https://github.com/vikingfou/Stella.git
   cd Stella
   ```
3. Installe la seule dépendance :
   ```
   pip install -r requirements.txt
   ```
4. Lance STELLA :
   ```
   python stella.py
   ```
5. Au premier lancement, colle ta clé API du fournisseur choisi (voir
   ci-dessous). Elle est enregistrée dans un fichier local **ignoré par git**
   — elle ne quitte jamais ton ordinateur.

## 🔑 Fournisseurs d'intelligence

STELLA est multi-fournisseurs. Par défaut : **Gemini (palier gratuit)**.

| Fournisseur | Clé | Coût | Fichier de clé |
|---|---|---|---|
| **Gemini** (défaut) | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) — gratuit, sans carte | Palier gratuit (limité en requêtes/minute) | `cle_gemini.local` |
| **Mistral** | [console.mistral.ai/api-keys](https://console.mistral.ai/api-keys) | Nécessite un budget API activé ([admin.mistral.ai](https://admin.mistral.ai/subscription) → Billing → pay-as-you-go) | `cle_api.local` |

Pour changer de fournisseur, définis la variable d'environnement
`STELLA_FOURNISSEUR` avant de lancer :

```
set STELLA_FOURNISSEUR=mistral
python stella.py
```

Avec le palier gratuit Gemini, si tu vois « Quota gratuit atteint », attends
quelques instants et réessaie : les limites sont par minute/jour.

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
- **Mémoire durable** : préférences et résumés des analyses précédentes
  (`memoire_durable.local.json`, ignoré par git). STELLA s'en sert pour
  comparer les situations d'une observation à l'autre.

## Architecture

```
stella.py            Lanceur
coeur.py             Orchestration (personnalité + vision + mémoire + IA)
interface.py         Fenêtre tkinter v2 (4 onglets, personnalisation, surveillance)
surveillance.py      Surveillance visuelle automatique (thread, arrêt propre)
preferences.py       Préférences d'apparence sauvegardées (couleurs, police, bannière)
vision.py            Capture d'écran (mss) — lecture seule, aucun contrôle PC
analyse.py           Prompts d'analyse (honnêteté visuelle, comparaisons)
memoire.py           Mémoire de session + mémoire durable + résumés
personnalite.py      Persona STELLA + règles fondamentales
client_ia.py         Client IA multi-fournisseurs (Gemini gratuit / Mistral)
client_mistral.py    Client Mistral (utilisé quand STELLA_FOURNISSEUR=mistral)
config.py            Clés API sécurisées + réglages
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
- **Plus tard** : comparaison M1/M30 guidée, voix, plusieurs instruments,
  résumés d'anciens échanges.

## Avertissement

STELLA est un **outil d'aide à la réflexion**, pas un conseiller financier.
Les marchés sont risqués : chaque décision et chaque opération t'appartiennent.
