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
5. Au premier lancement, colle ta **clé API Mistral**
   ([console.mistral.ai/api-keys](https://console.mistral.ai/api-keys)).
   Elle est enregistrée dans `cle_api.local`, un fichier **ignoré par git** —
   elle ne quitte jamais ton ordinateur.

> ⚠️ **Budget API obligatoire** : l'API Mistral nécessite un compte avec
> facturation activée. Va sur [admin.mistral.ai](https://admin.mistral.ai/subscription)
> → **Billing** et active le **pay-as-you-go** avec des crédits prépayés.
> C'est très économique : ~0,15 $ par million de tokens d'entrée avec
> `mistral-small` — quelques dollars couvrent des milliers de messages.
> Sans budget actif, l'API répond l'erreur **402 / code 2314** (STELLA
> t'affiche un message explicite dans ce cas).

## Utilisation

- 💬 **Discute** avec STELLA dans la fenêtre (touche Entrée pour envoyer).
- 🖼 **« Choisir la zone »** : un calque transparent apparaît — encadre ton
  graphique eToro en glissant la souris, puis relâche. STELLA mémorise la zone.
- 📸 **« Regarde mon écran »** : STELLA capture la zone choisie, l'analyse et
  te donne son avis (l'aperçu de la capture apparaît dans la conversation).
- ⚙ **Réglages** : changer de clé API.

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
coeur.py             Orchestration (personnalité + vision + mémoire + Mistral)
interface.py         Fenêtre tkinter (chat, captures, zone eToro, réglages)
vision.py            Capture d'écran (mss) — lecture seule, aucun contrôle PC
analyse.py           Prompts d'analyse (honnêteté visuelle, comparaisons)
memoire.py           Mémoire de session + mémoire durable + résumés
personnalite.py      Persona STELLA + règles fondamentales
client_mistral.py    Client API Mistral (texte + vision), modulaire
config.py            Clé API sécurisée + réglages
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
- **v2 (prévu)** : comparaison M1/M30 guidée (STELLA demande de basculer),
  mode surveillance avec alertes uniquement sur changements pertinents,
  détection d'instruments affichés.
- **Plus tard** : voix, plusieurs instruments, résumés d'anciens échanges.

## Avertissement

STELLA est un **outil d'aide à la réflexion**, pas un conseiller financier.
Les marchés sont risqués : chaque décision et chaque opération t'appartiennent.
