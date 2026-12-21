# AgriPredict Streamlit

Tableau de bord agricole : choisissez une culture et un pays, visualisez les rendements de référence, ajoutez vos récoltes, obtenez une estimation et un conseil de saison, ou importez un CSV pour analyser plusieurs parcelles.

Les modèles sont chargés depuis [Ephrem-dev01/agripredict-modeles](https://huggingface.co/Ephrem-dev01/agripredict-modeles), un dépôt public Hugging Face de type Model. Si le dépôt est temporairement inaccessible, l’application utilise le modèle local du dépôt GitHub.

## Exécution locale

Depuis la racine du dépôt :

```bash
streamlit run streamlit_space/app.py
```

L’application utilise les fichiers du dépôt dans `data/` et les modèles dans `models/modeles_cultures_v2/`.

## Publication gratuite sur Streamlit Community Cloud

Connectez le dépôt GitHub à [Streamlit Community Cloud](https://share.streamlit.io/), puis choisissez la branche `main` et le fichier `streamlit_space/app.py`. Community Cloud installe les dépendances depuis ce sous-dossier.

## Republier les modèles sur Hugging Face

Après avoir entraîné les modèles avec `python scripts/entrainer_modeles.py`, connectez-vous avec `hf auth login`, puis lancez à la racine :

```bash
python scripts/publier_modeles_hf.py --repo-id Ephrem-dev01/agripredict-modeles
```

Ce dépôt public Model héberge les fichiers sérialisés et leur carte de modèle. Il ne lance pas de serveur d’inférence facturé : Streamlit télécharge les modèles et les exécute dans son propre hébergement.
