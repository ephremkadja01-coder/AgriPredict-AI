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

AgriPredict est une application web Django qui aide les agriculteurs et les conseillers à suivre les rendements, estimer une prochaine récolte et choisir un conseil pratique pour la saison.

Le dépôt contient également une interface Streamlit simplifiée, déployable gratuitement sur [Streamlit Community Cloud](https://share.streamlit.io/). Elle se trouve dans `streamlit_space/app.py`. Ses modèles sont publiés dans le dépôt public Hugging Face [Ephrem-dev01/agripredict-modeles](https://huggingface.co/Ephrem-dev01/agripredict-modeles).

## Démarrage local

Python 3.12 ou plus récent est requis.

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows PowerShell
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Ouvrir `http://127.0.0.1:8000`. Les observations personnelles sont conservées dans la session du navigateur.

## Ce que l’agriculteur peut faire

1. Choisir une culture et un pays avec des noms lisibles.
2. Consulter les dernières récoltes et les conditions climatiques disponibles.
3. Ajouter son propre rendement et le comparer au repère du pays.
4. Saisir la surface cultivée et choisir sa priorité : pluie, ravageurs, sol ou coût des intrants.
5. Voir le rendement estimé, la production totale sur sa surface et un conseil correspondant.
6. Pour les conseillers, importer un CSV et télécharger les estimations ligne par ligne.

Quand un modèle spécialisé n’est pas disponible, l’application répond avec la moyenne des trois dernières récoltes disponibles. Le résultat indique la méthode utilisée. Le fichier CSV de l’onglet analyse en lot distingue aussi les prédictions des références historiques.

## Architecture

```text
.
├── agripredict/                  # Paramètres, routes et serveur WSGI Django
├── dashboard/                    # Formulaires, vues et logique de prévision
├── templates/                    # Pages HTML accessibles et réactives
├── static/dashboard.css          # Styles clairs et adaptés au mobile
├── data/                         # Données historiques et jeux train/test
├── models/modeles_cultures_v2/   # Modèles actifs à 11 variables
├── models/modeles_cultures/      # Anciens modèles conservés pour référence
├── scripts/                      # Préparation, entraînement et publication
├── Dockerfile                    # Conteneur Django / Gunicorn
└── requirements.txt
```

## Données et modèles

Le tableau de bord utilise `data/yield_prediction_v2.csv`, avec les rendements historiques par culture, pays et année. Les prédictions utilisent les modèles de `models/modeles_cultures_v2/`, entraînés avec scikit-learn `1.7.2` sur 11 variables.

Les anciens artefacts de `models/modeles_cultures/` attendent sept variables dérivées absentes des CSV source. Django ne les charge pas. Si aucun modèle v2 n’est disponible pour une culture ou si ses données d’entraînement ne permettent pas de l’identifier sans ambiguïté, le tableau de bord affiche une moyenne historique à la place.

Les rendements saisis par l’utilisateur sont attachés à sa session Django ; aucun compte utilisateur ni profil permanent n’est créé. Les données de référence restent agrégées par pays et culture, tandis que les valeurs entrées par le producteur sont affichées séparément.

## Préparer et évaluer les modèles

Fusion des rendements et des données météo :

```bash
python scripts/fusion.py --rendements rendements.csv --climat climat.csv --sortie data/yield_prediction_v2.csv
```

Séparation stable en apprentissage et test :

```bash
python scripts/split_data.py --seed 42 --test-size 0.2
```

Entraînement reproductible (53 cultures avec au moins 20 observations) :

```bash
python scripts/entrainer_modeles.py
```

Cette commande écrit dans `models/modeles_cultures_v2/` et actualise ses métadonnées. Évaluation sur le jeu de test :

```bash
python scripts/evaluer_modeles.py
```

Le rapport est créé dans `reports/evaluation_modeles.csv`.

## Publication sur Hugging Face Spaces

Le dépôt utilise le SDK Docker de Hugging Face Spaces sur le port `7860`. Après installation des dépendances et authentification (`hf auth login`), exécuter :

```bash
python scripts/publier_space.py --repo-id Ephrem-dev01/agripredict
```

Le script crée un Space public, crée le secret `DJANGO_SECRET_KEY` s’il n’existe pas, puis envoie les fichiers du projet. Hugging Face construit et démarre ensuite le conteneur Django/Gunicorn.

L’hébergement public des fichiers modèles est indépendant des Spaces Docker : les poids sont publiés dans le dépôt Model ci-dessus. Pour les republier après réentraînement :

```bash
python scripts/publier_modeles_hf.py --repo-id Ephrem-dev01/agripredict-modeles
```

## Déploiement gratuit de Streamlit

La version Streamlit peut être publiée depuis le dépôt GitHub sans abonnement Hugging Face :

1. Ouvrir [Streamlit Community Cloud](https://share.streamlit.io/) et se connecter avec le compte GitHub qui a accès au dépôt.
2. Choisir **Create app**, puis le dépôt `ephremkadja01-coder/AgriPredict-AI` et la branche `main`.
3. Indiquer `streamlit_space/app.py` comme fichier principal, puis lancer le déploiement.

Community Cloud installe les dépendances de `streamlit_space/requirements.txt`. Les données restent dans le dépôt GitHub et l’application télécharge les modèles du dépôt Hugging Face public. Les modifications poussées sur `main` sont ensuite déployées automatiquement. Les instructions détaillées sont dans [`streamlit_space/README.md`](streamlit_space/README.md).

## Dépendances principales

- Django 5.2 LTS pour l’application web.
- Gunicorn et WhiteNoise pour servir Django et les fichiers statiques.
- pandas, Joblib et scikit-learn 1.7.2 pour les données et modèles.

## Licence

Aucun fichier de licence n’est fourni. Les conditions de réutilisation du code, des données et des modèles restent à préciser par les responsables du projet.
