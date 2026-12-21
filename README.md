---
title: AgriPredict
emoji: 🌾
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# 🌾 AgriPredict

**AgriPredict aide les producteurs et les conseillers agricoles à explorer l’évolution des rendements et à préparer une nouvelle saison.** L’application affiche les observations historiques agrégées par culture et pays, puis propose une estimation quand les données d’entraînement permettent de relier correctement le modèle à cette sélection.

> Les résultats sont des estimations statistiques, pas des garanties de récolte, des conseils agronomiques ni des prévisions météo.

## Lancer l’application

Python 3.10 ou plus récent est requis.

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows PowerShell
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Ouvrir l’adresse locale affichée par Streamlit, généralement `http://localhost:8501`.

## Publication sur Hugging Face Spaces

Le dépôt comprend un `Dockerfile` et les métadonnées nécessaires à un Space Docker (port `7860`). Les modèles sont chargés avec scikit-learn `1.7.2`, la version enregistrée dans les 53 artefacts fournis.

1. Se connecter à son compte Hugging Face dans le terminal avec `hf auth login`.
2. Publier le Space public avec son propre identifiant :

```bash
python scripts/publier_space.py --repo-id VOTRE_NOM/agripredict
```

Le script affiche l’adresse du Space après l’envoi. Hugging Face construit l’image Docker ; le premier démarrage peut prendre plusieurs minutes. Le Space doit être public pour partager son URL librement.

## Parcours dans l’application

Dans le menu, choisir une culture puis un pays. Le tableau de bord présente le rendement le plus récent, son évolution, les années disponibles et les conditions climatiques de la dernière observation.

L’onglet **Estimation de la saison** réutilise les conditions climatiques de la dernière année documentée pour estimer l’année suivante. Cela permet de ne pas demander au producteur de saisir des variables climatiques techniques. L’écran précise cette hypothèse et n’affiche une estimation que si le lien entre culture, pays et modèle est univoque.

L’onglet **Plusieurs parcelles** est destiné aux conseillers et équipes techniques. Il accepte un CSV avec les variables d’entrée du modèle et permet de récupérer les estimations en lot. Cette fonction n’a pas été validée avec des mesures propres à une parcelle : les modèles restent entraînés sur des données agrégées.

## Variables du modèle

| Colonne | Description |
| --- | --- |
| `Year` | Année de l’observation ou de la simulation |
| `Precip_Moyenne_Region` | Précipitations moyennes de la région |
| `Temp_Moyenne_Annuelle_POWER` | Température annuelle moyenne |
| `Rayonnement_Solaire_Moyen` | Rayonnement solaire moyen |
| `GWETTOP` | Indicateur d’humidité du sol en surface |
| `T2M_MAX`, `T2M_MIN` | Températures maximale et minimale à 2 m |
| `WS2M` | Vitesse du vent à 2 m |
| `PS` | Pression de surface |
| `Area_Code` | Code de zone encodé pour le modèle |
| `Item_Code` | Code de culture encodé pour le modèle |

La cible est `Value`. Les unités de toutes les mesures ne sont pas documentées de façon complète dans le dépôt ; l’application affiche l’unité de rendement portée par les données source.

## Organisation

```text
.
├── app.py                         # Tableau de bord Streamlit
├── data/                          # Observations et jeux de données train/test
├── models/modeles_cultures/       # Modèles Random Forest sérialisés par culture
├── notebooks/                     # Emplacements des explorations historiques
├── scripts/fusion.py              # Fusion rendement et météo
├── scripts/split_data.py          # Séparation reproductible train/test
├── scripts/entrainer_modeles.py   # Entraînement reproductible des modèles
├── scripts/evaluer_modeles.py     # Métriques par culture sur le jeu de test
├── scripts/publier_space.py       # Publication vers Hugging Face Spaces
├── Dockerfile                     # Image du Space Streamlit
└── requirements.txt
```

## Reproduire le flux de données et de modèles

Le fichier consolidé `data/yield_prediction_v2.csv` est déjà fourni. Pour le reconstruire à partir de fichiers séparés, le fichier rendement doit inclure `Area` et `Year`, et le fichier météo doit contenir une ligne unique par `Area` et `Year` ainsi que les huit variables climatiques indiquées plus haut :

```bash
python scripts/fusion.py --rendements rendements.csv --climat climat.csv --sortie data/yield_prediction_v2.csv
```

La séparation garde la cible `Yield` et produit les quatre fichiers train/test. La graine est fixée à 42 par défaut :

```bash
python scripts/split_data.py --seed 42 --test-size 0.2
```

L’entraînement écrit un Random Forest par `Item_Code`. **Il remplace les modèles portant les mêmes codes dans le dossier de sortie** ; utiliser un dossier séparé pour comparer avant de remplacer les artefacts fournis :

```bash
python scripts/entrainer_modeles.py --output-dir models/candidats
```

Évaluer un dossier de modèles sur le jeu de test :

```bash
python scripts/evaluer_modeles.py --models-dir models/modeles_cultures
```

Le rapport CSV est écrit dans `reports/evaluation_modeles.csv` et comprend MAE, RMSE, R² et le nombre de lignes évaluées pour chaque culture.

## Données et limites

- `yield_prediction_v2.csv` contient des noms de cultures et de pays, des années, des valeurs de rendement et des variables climatiques. L’application s’appuie dessus pour fournir des choix lisibles.
- Les observations sont agrégées par pays, culture et année. Elles ne décrivent pas les sols, les pratiques ou les rendements d’une exploitation individuelle.
- Les fichiers `X_train.csv` et `y_train.csv` gardent des codes numériques. L’application ne relie une estimation aux libellés source que lorsque les observations d’entraînement permettent d’établir un lien non ambigu.
- Pour l’année estimée, les variables climatiques sont reprises de la dernière année disponible. Aucun service météo ni actualisation des observations n’est connecté.
- Les performances et la représentativité locale doivent être vérifiées avec le script d’évaluation avant d’utiliser les estimations pour prendre une décision importante.
- Les artefacts Joblib ne doivent être chargés que s’ils proviennent d’une source de confiance.
- Les notebooks livrés sont vides ; les scripts fournissent désormais un flux reproductible de fusion, séparation, entraînement et évaluation.

Pour un déploiement partagé, placer Streamlit derrière HTTPS et un contrôle d’accès adapté. Les données sont actuellement lues depuis des fichiers locaux ; aucun stockage multi-utilisateur, compte producteur, service météo ni mécanisme de synchronisation distante n’est configuré.

## Licence

Aucun fichier de licence n’est fourni. Les conditions de réutilisation du code, des données et des modèles restent à préciser par les responsables du projet.
