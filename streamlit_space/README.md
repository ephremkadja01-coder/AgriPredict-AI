---
title: AgriPredict Streamlit
emoji: 🌾
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# AgriPredict Streamlit

Tableau de bord agricole : choisissez une culture et un pays, visualisez les rendements de référence, ajoutez vos récoltes, obtenez une estimation et un conseil de saison, ou importez un CSV pour analyser plusieurs parcelles.

## Exécution locale

Depuis la racine du dépôt :

```bash
streamlit run streamlit_space/app.py
```

L’application utilise les fichiers du dépôt dans `data/` et les modèles dans `models/modeles_cultures_v2/`.

## Publication Hugging Face

Connectez-vous avec `hf auth login`, puis lancez depuis la racine du dépôt :

```bash
python scripts/publier_streamlit.py --repo-id Ephrem-dev01/agripredict
```

Le script assemble uniquement l’application, ses données et ses modèles dans un dossier temporaire, puis les envoie vers le Space Docker. Hugging Face doit autoriser la création d’un Space Docker sur votre compte.
