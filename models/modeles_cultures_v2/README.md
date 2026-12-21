---
language:
- fr
library_name: scikit-learn
tags:
- agriculture
- yield-prediction
- regression
---

# AgriPredict · modèles de rendement

Cette collection contient 53 modèles `RandomForestRegressor`, un par code de culture disponible. Ils estiment le rendement (`Value`) à partir de 11 variables agricoles et climatiques. La définition exacte des variables et les paramètres d’entraînement sont dans `metadata.json`.

## Chargement dans AgriPredict

L’application télécharge le modèle correspondant à `Item_Code` depuis ce dépôt avec `huggingface_hub` et `joblib`. Ces fichiers sont sérialisés avec scikit-learn 1.7.2 ; il faut garder une version compatible pour les charger.

## Limites d’utilisation

Les modèles ont été entraînés sur les observations présentes dans le jeu de données AgriPredict. Les résultats sont des estimations statistiques et ne remplacent pas une validation agronomique locale. Vérifiez les unités, les entrées climatiques et les performances dans la zone visée avant toute décision de production.

## Réutilisation

Les artefacts sont publiés pour rendre l’application reproductible. Les droits et licences des jeux de données d’origine sont distincts et doivent être vérifiés avant toute réutilisation des données.
