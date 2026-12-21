"""Accès aux données, chargement des modèles et calculs d’estimation."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from django.conf import settings

DATA_DIR = settings.BASE_DIR / "data"
MODELS_DIR = settings.BASE_DIR / "models" / "modeles_cultures_v2"
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]
CLIMATE = FEATURES[1:9]
PRIORITY_ADVICE = {
    "water": "Suivez l’installation des pluies et l’humidité du sol. Ajustez la date de semis à la pluie locale et gardez le sol couvert lorsque c’est adapté à votre culture.",
    "pests": "Inspectez la parcelle régulièrement, identifiez le ravageur et notez les dégâts. Choisissez une lutte adaptée après vérification du seuil d’intervention local.",
    "soil": "Repérez les zones faibles et, si possible, faites analyser le sol avant d’ajuster la fumure. Comparez les résultats entre les zones de la parcelle.",
    "cost": "Notez le coût des semences, de la fumure et des traitements avec le rendement obtenu. Priorisez les dépenses qui améliorent le résultat sur votre parcelle.",
    "none": "Gardez votre rendement saisi comme repère. Notez les dates de semis, la pluie et les pratiques de cette saison pour retrouver ce qui a bien marché.",
}


@lru_cache(maxsize=1)
def load_yield_data() -> pd.DataFrame:
    path = DATA_DIR / "yield_prediction_v2.csv"
    frame = pd.read_csv(path)
    required = {"Area", "Item", "Year", "Element", "Unit", "Value", *CLIMATE}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError("Colonnes absentes du jeu de données : " + ", ".join(missing))
    frame = frame.loc[frame["Element"].eq("Yield")].copy()
    frame["Year"] = pd.to_numeric(frame["Year"], errors="coerce")
    frame["Value"] = pd.to_numeric(frame["Value"], errors="coerce")
    for column in CLIMATE:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.dropna(subset=["Area", "Item", "Year", "Value"])


@lru_cache(maxsize=1)
def load_crosswalk() -> pd.DataFrame:
    x = pd.read_csv(DATA_DIR / "X_train.csv")
    y = pd.read_csv(DATA_DIR / "y_train.csv")
    source = load_yield_data().copy()
    if len(x) != len(y):
        return pd.DataFrame()
    train = x.copy()
    train["Value"] = pd.to_numeric(y["Value"], errors="coerce")
    keys = ["Year", *CLIMATE, "Value"]
    for column in keys:
        train[column] = pd.to_numeric(train[column], errors="coerce").round(6)
        source[column] = pd.to_numeric(source[column], errors="coerce").round(6)
    source = source.dropna(subset=keys + ["Area", "Item"])
    return train.merge(source[keys + ["Area", "Item"]].drop_duplicates(), on=keys, how="inner")


@lru_cache(maxsize=64)
def load_model(code: int):
    path = MODELS_DIR / f"modele_culture_{code}.joblib"
    if not path.is_file():
        raise FileNotFoundError(f"Modèle absent pour le code culture {code}.")
    return joblib.load(path)


@lru_cache(maxsize=1)
def historical_yield_by_code() -> dict[float, float]:
    x = pd.read_csv(DATA_DIR / "X_train.csv", usecols=["Item_Code"])
    y = pd.read_csv(DATA_DIR / "y_train.csv", usecols=["Value"])
    if len(x) != len(y):
        return {}
    values = pd.DataFrame({
        "Item_Code": pd.to_numeric(x["Item_Code"], errors="coerce"),
        "Value": pd.to_numeric(y["Value"], errors="coerce"),
    }).dropna()
    return values.groupby("Item_Code")["Value"].mean().to_dict()


def predict_batch(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    missing = [column for column in FEATURES if column not in frame.columns]
    if missing:
        raise ValueError("Colonnes manquantes : " + ", ".join(missing))
    results = frame.copy()
    results[FEATURES] = results[FEATURES].apply(pd.to_numeric, errors="coerce")
    results[FEATURES] = results[FEATURES].replace([float("inf"), float("-inf")], float("nan"))
    if results[FEATURES].isna().any(axis=None):
        raise ValueError("Certaines lignes contiennent une valeur absente ou non numérique.")
    for column in ("Year", "Area_Code", "Item_Code"):
        if results[column].mod(1).ne(0).any() or results[column].lt(0).any():
            raise ValueError(f"{column} doit contenir des nombres entiers positifs.")

    results["Rendement_estime"] = float("nan")
    results["Methode"] = ""
    baselines = historical_yield_by_code()
    unavailable = []
    for code, indexes in results.groupby("Item_Code").groups.items():
        code = int(code)
        try:
            model = load_model(code)
            names = getattr(model, "feature_names_in_", None)
            if model.n_features_in_ != len(FEATURES) or (names is not None and list(names) != FEATURES):
                raise ValueError("Schéma du modèle incompatible")
            results.loc[indexes, "Rendement_estime"] = model.predict(results.loc[indexes, FEATURES])
            results.loc[indexes, "Methode"] = "Modèle de culture"
            continue
        except (OSError, ValueError, TypeError, AttributeError, RuntimeError, EOFError, ImportError):
            pass
        if float(code) in baselines:
            results.loc[indexes, "Rendement_estime"] = float(baselines[float(code)])
            results.loc[indexes, "Methode"] = "Moyenne historique de la culture"
        else:
            results.loc[indexes, "Methode"] = "Référence indisponible : code culture inconnu"
            unavailable.append(str(code))
    return results, sorted(set(unavailable))


def project_yield(history: pd.DataFrame) -> tuple[float, str]:
    latest = history.sort_values("Year").iloc[-1]
    try:
        crosswalk = load_crosswalk()
        match = crosswalk.loc[crosswalk["Item"].eq(latest["Item"]) & crosswalk["Area"].eq(latest["Area"])]
        pairs = match[["Item_Code", "Area_Code"]].drop_duplicates() if not match.empty else pd.DataFrame()
        if len(pairs) == 1 and all(pd.notna(latest[column]) for column in CLIMATE):
            item_code = int(pairs.iloc[0]["Item_Code"])
            model = load_model(item_code)
            if model.n_features_in_ == len(FEATURES):
                row = {"Year": int(latest["Year"]) + 1, **{name: float(latest[name]) for name in CLIMATE}}
                row.update({"Area_Code": int(pairs.iloc[0]["Area_Code"]), "Item_Code": item_code})
                values = pd.DataFrame([[row[name] for name in FEATURES]], columns=FEATURES)
                prediction = float(model.predict(values)[0])
                if pd.notna(prediction):
                    return prediction, f"Modèle de culture · météo de référence : {int(latest['Year'])}"
    except (OSError, ValueError, TypeError, AttributeError, KeyError, EOFError, ImportError, RuntimeError):
        pass

    recent = pd.to_numeric(history.sort_values("Year")["Value"], errors="coerce").dropna().tail(3)
    if recent.empty:
        raise ValueError("Aucun rendement passé ne permet de calculer un repère.")
    return float(recent.mean()), f"Moyenne des {len(recent)} dernières récoltes observées"


def personalized_advice(priority: str, history: pd.DataFrame, observations: dict) -> tuple[str, str | None]:
    advice = PRIORITY_ADVICE.get(priority, PRIORITY_ADVICE["none"])
    if not observations:
        return advice, None
    personal_year = max(int(year) for year in observations)
    personal_value = float(observations.get(str(personal_year), observations.get(personal_year)))
    same_year = history.loc[history["Year"].eq(personal_year)]
    reference = float(same_year.iloc[-1]["Value"]) if not same_year.empty else float(history.sort_values("Year").iloc[-1]["Value"])
    difference = personal_value - reference
    if difference > 0:
        comparison = f"Votre rendement saisi dépasse le repère de {format_yield(difference, str(history.iloc[-1]['Unit']))}. Notez les pratiques et variétés utilisées cette saison."
    elif difference < 0:
        comparison = f"Votre rendement saisi est sous le repère de {format_yield(abs(difference), str(history.iloc[-1]['Unit']))}. Comparez d’abord la pluie reçue, la date de semis et l’état du sol."
    else:
        comparison = "Votre rendement saisi correspond au repère du pays."
    return advice, comparison


def format_yield(value: float, unit: str) -> str:
    return f"{value:,.1f} {unit}".replace(",", " ")


def chart_rows(history: pd.DataFrame, observations: dict) -> list[dict]:
    official = {int(row.Year): float(row.Value) for row in history.itertuples()}
    personal = {int(year): float(value) for year, value in observations.items()}
    years = sorted(set(official) | set(personal))
    maximum = max([*official.values(), *personal.values(), 1])
    return [
        {
            "year": year,
            "official": official.get(year),
            "personal": personal.get(year),
            "has_official": year in official,
            "has_personal": year in personal,
            "official_height": max(4, round(official[year] / maximum * 100)) if year in official else 0,
            "personal_height": max(4, round(personal[year] / maximum * 100)) if year in personal else 0,
        }
        for year in years
    ]
