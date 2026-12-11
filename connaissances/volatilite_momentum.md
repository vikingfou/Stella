# Volatilité et momentum

## Volatilité
La volatilité mesure l'amplitude des mouvements du prix sur une période. Forte volatilité = gros écarts, mèches longues, risque élargi. Faible volatilité = compression, souvent suivie d'une expansion (les périodes calmes préparent les mouvements).

## ATR (Average True Range)
L'ATR mesure la taille moyenne réelle des bougies (mèches comprises) sur N périodes. Usages :
- dimensionner un Stop Loss : SL = entrée ± 1,5 à 2 × ATR plutôt qu'un nombre de points arbitraire ;
- évaluer si un mouvement est anormalement grand ou petit pour l'actif et l'unité de temps ;
- adapter la taille de position quand la volatilité explose.

## Momentum
Le momentum mesure la vitesse du mouvement. Un prix peut monter avec un momentum décroissant : c'est un signal d'usure, pas encore de retournement.

## Indicateurs de momentum
- RSI (0-100) : au-dessus de 70 = zone de surachat, sous 30 = zone de survente. Une zone de surachat dans une forte tendance n'est PAS un signal de vente automatique — les fortes tendances restent surachetées longtemps.
- MACD : croisement de ses deux lignes et passage au-dessus/en dessous de zéro ; les divergences prix/MACD sont son usage le plus intéressant.
- ROC / momentum brut : différence de prix sur N périodes.

## Erreurs classiques
- Vendre parce que « c'est suracheté » dans une tendance forte.
- Ignorer l'unité de temps : RSI M1 et RSI H4 racontent des histoires différentes.
- Utiliser trop d'indicateurs redondants (trois indicateurs de momentum = un seul avis répété trois fois).
