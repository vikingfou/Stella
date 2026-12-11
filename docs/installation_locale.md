# STELLA AI — Installation du moteur local

Ce guide explique comment faire tourner l'intelligence de STELLA entièrement
sur ton PC, sans clé API ni service externe.

## 1. Installer Ollama

Télécharge Ollama : https://ollama.com/download (Windows, macOS, Linux).
Après l'installation, Ollama tourne en arrière-plan sur ton PC et expose son
API sur `http://127.0.0.1:11434` — rien ne sort de ta machine.

Vérification :

```
ollama --version
```

## 2. Choisir et télécharger un modèle

Le modèle par défaut de STELLA AI est **qwen2.5:7b** : bon en français,
raisonnement correct, environ 4,7 Go (nécessite ~8 Go de RAM).

```
ollama pull qwen2.5:7b
```

Autres choix selon ton PC :

| Modèle | Taille | RAM conseillée | Pour qui |
|---|---|---|---|
| `qwen2.5:3b` | ~2 Go | 4 Go | PC modeste, réponses plus rapides et simples |
| `qwen2.5:7b` (défaut) | ~4,7 Go | 8 Go | Bon équilibre qualité/vitesse |
| `qwen2.5:14b` | ~9 Go | 16 Go | Meilleur raisonnement, plus lent |
| `mistral:7b` | ~4,1 Go | 8 Go | Alternative rapide en français |
| `llama3.1:8b` | ~4,7 Go | 8 Go | Alternative polyvalente |

Pour l'analyse de captures d'écran (onglet Graphiques), un modèle « vision »
est utilisé : par défaut `qwen2.5vl:7b`.

```
ollama pull qwen2.5vl:7b
```

## 3. Choisir le modèle utilisé par STELLA

Variables d'environnement (avant de lancer `python stella.py`) :

```
set STELLA_MODELE_LOCAL=qwen2.5:14b
set STELLA_MODELE_LOCAL_VISION=qwen2.5vl:7b
set STELLA_URL_OLLAMA=http://127.0.0.1:11434
```

(Linux/macOS : `export STELLA_MODELE_LOCAL=qwen2.5:14b` à la place.)

Ou pour repasser temporairement à un fournisseur en ligne :

```
set STELLA_FOURNISSEUR=gemini
python stella.py
```

## 4. Vérifier que tout fonctionne

```
python -m unittest discover tests -v
```

Tous les tests passent sans réseau : ils simulent le moteur. Pour un test
réel, lance STELLA et dis bonjour : si Ollama n'est pas lancé, STELLA te
dira précisément quoi faire (message d'erreur explicite, jamais de blocage).

## 5. Charger et remplacer des modèles

Lister les modèles installés (depuis Ollama directement) :

```
ollama list
```

Télécharger un autre modèle :

```
ollama pull mistral:7b
```

Supprimer un modèle devenu inutile :

```
ollama rm qwen2.5:3b
```

Dans le code, `gestionnaire_modeles.py` fait la même chose via l'API locale
(`liste_modeles()`, `telecharger()`, `supprimer()`) et `client_local.py`
envoie les conversations au moteur. Changer de moteur (llama.cpp, LM Studio…)
ne demande que d'adapter ces deux modules : le reste de l'application n'en
dépend pas.

## 6. Architecture modulaire

```
interface / surveillance          (application STELLA)
        │
      coeur.py                    orchestration
   ┌────┼─────────────┬──────────────────────┐
memoire.py   base_connaissances.py   connecteur_ctrader.py
(session +   (RAG lexical sur        (CSV OHLC,
 durable +    connaissances/*.md)     lecture seule)
 session
 sauvegardée)
        │
   client_ia.py                  (point d'entrée unique)
   ┌────┴──────────┐
client_local.py   client_gemini / client_mistral
(STELLA AI —      (secours en ligne, optionnels)
 défaut)
```

Chaque module est injectable et testable indépendamment : les tests n'utilisent
jamais le réseau.

## 7. Données de marché locales (cTrader)

Exporte des bougies OHLC en CSV dans `donnees_ctrader/`, nommées
`instrument_unite.csv` (ex. `nasdaq_m15.csv`, `btcusd_m1.csv`, `or_m30.csv`).

Ce connecteur est **strictement en lecture seule** : il importe des fichiers,
ne se connecte à aucune API de trading et ne passe jamais d'ordre. La règle
spectatrice de STELLA est garantie par construction.
