"""Version Streamlit autonome d’AgriPredict pour un Space Docker."""

import os
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
from huggingface_hub import hf_hub_download

APP_DIR = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("AGRIPREDICT_ROOT", APP_DIR if (APP_DIR / "data").exists() else APP_DIR.parent))
DATA = ROOT / "data"
MODELS = ROOT / "models" / "modeles_cultures_v2"
HF_MODEL_REPO = os.environ.get("AGRIPREDICT_MODEL_REPO", "Ephrem-dev01/agripredict-modeles")
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]
CLIMATE = FEATURES[1:9]
ADVICE = {
    "Pluie et manque d’eau": "Suivez l’installation des pluies et l’humidité du sol. Ajustez la date de semis à la pluie locale et gardez le sol couvert si cela convient à la culture.",
    "Ravageurs ou maladies": "Inspectez la parcelle régulièrement, identifiez le ravageur et notez les dégâts. Choisissez une lutte adaptée au seuil d’intervention local.",
    "Fertilité du sol": "Repérez les zones faibles et faites analyser le sol si possible avant d’ajuster la fumure. Comparez les résultats entre les zones.",
    "Coût des intrants": "Notez le coût des semences, de la fumure et des traitements avec le rendement obtenu. Priorisez les dépenses qui améliorent le résultat.",
    "Aucun problème particulier": "Gardez votre rendement saisi comme repère et notez les dates de semis, la pluie et les pratiques de cette saison.",
}


@st.cache_data
def load_data():
    frame = pd.read_csv(DATA / "yield_prediction_v2.csv")
    frame = frame.loc[frame["Element"].eq("Yield")].copy()
    frame["Year"] = pd.to_numeric(frame["Year"], errors="coerce")
    frame["Value"] = pd.to_numeric(frame["Value"], errors="coerce")
    for name in CLIMATE:
        frame[name] = pd.to_numeric(frame[name], errors="coerce")
    return frame.dropna(subset=["Area", "Item", "Year", "Value"])


@st.cache_data
def load_crosswalk():
    x = pd.read_csv(DATA / "X_train.csv")
    y = pd.read_csv(DATA / "y_train.csv")
    source = load_data().copy()
    train = x.copy()
    train["Value"] = pd.to_numeric(y["Value"], errors="coerce")
    keys = ["Year", *CLIMATE, "Value"]
    for key in keys:
        train[key] = pd.to_numeric(train[key], errors="coerce").round(6)
        source[key] = pd.to_numeric(source[key], errors="coerce").round(6)
    return train.merge(source[keys + ["Area", "Item"]].drop_duplicates(), on=keys, how="inner")


@st.cache_resource
def model_for(code: int):
    filename = f"modeles_cultures_v2/modele_culture_{code}.joblib"
    try:
        model_path = hf_hub_download(repo_id=HF_MODEL_REPO, filename=filename, repo_type="model")
    except Exception:
        model_path = MODELS / f"modele_culture_{code}.joblib"
    return joblib.load(model_path)


def estimate(history):
    latest = history.sort_values("Year").iloc[-1]
    try:
        crosswalk = load_crosswalk()
        matched = crosswalk.loc[crosswalk["Item"].eq(latest["Item"]) & crosswalk["Area"].eq(latest["Area"])]
        pairs = matched[["Item_Code", "Area_Code"]].drop_duplicates() if not matched.empty else pd.DataFrame()
        codes = {int(path.stem.removeprefix("modele_culture_")) for path in MODELS.glob("modele_culture_*.joblib")}
        if len(pairs) == 1 and int(pairs.iloc[0]["Item_Code"]) in codes and all(pd.notna(latest[key]) for key in CLIMATE):
            item_code = int(pairs.iloc[0]["Item_Code"])
            model = model_for(item_code)
            row = {"Year": int(latest["Year"]) + 1, **{key: float(latest[key]) for key in CLIMATE}, "Area_Code": int(pairs.iloc[0]["Area_Code"]), "Item_Code": item_code}
            return float(model.predict(pd.DataFrame([[row[key] for key in FEATURES]], columns=FEATURES))[0]), f"Modèle de culture · météo observée en {int(latest['Year'])}"
    except (OSError, ValueError, TypeError, AttributeError, KeyError, EOFError, ImportError, RuntimeError):
        pass
    recent = pd.to_numeric(history.sort_values("Year")["Value"], errors="coerce").dropna().tail(3)
    return float(recent.mean()), f"Moyenne des {len(recent)} dernières récoltes observées"


def label_value(value, unit):
    return f"{value:,.1f} {unit}".replace(",", " ")


st.set_page_config(page_title="AgriPredict", page_icon="🌾", layout="wide")
st.markdown("""
<style>
  :root {color-scheme:light}
  .block-container {max-width:1180px;padding-top:1.7rem}
  [data-testid="stMetric"] {background:#f0f6eb;color:#18321b!important;border:1px solid #d6e3cf;padding:1rem;border-radius:14px}
  [data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"] {color:#18321b!important}
  [data-baseweb="select"] *,[data-baseweb="input"] * {color:#18321b!important}
  .hero {background:linear-gradient(110deg,#edf5e7,#f8faf5);border:1px solid #dce8d5;border-radius:18px;padding:22px 26px;margin:8px 0 20px}
  .hero h1 {color:#1d3023;margin:0 0 6px}.hero p {color:#526657;margin:0}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>🌾 AgriPredict</h1><p>Vos rendements, votre estimation et un conseil concret pour la saison.</p></div>', unsafe_allow_html=True)

try:
    data = load_data()
except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Données indisponibles : {exc}")
    st.stop()

with st.sidebar:
    st.header("Votre culture")
    cultures = sorted(data["Item"].dropna().unique().tolist())
    default_crop = "Bambara beans, dry" if "Bambara beans, dry" in cultures else cultures[0]
    culture = st.selectbox("Culture", cultures, index=cultures.index(default_crop))
    countries = sorted(data.loc[data["Item"].eq(culture), "Area"].dropna().unique().tolist())
    default_country = "Benin" if "Benin" in countries else countries[0]
    country = st.selectbox("Pays", countries, index=countries.index(default_country))

history = data.loc[data["Item"].eq(culture) & data["Area"].eq(country)].sort_values("Year")
latest = history.iloc[-1]
unit = str(latest["Unit"])
key = f"{country}::{culture}"
observations = st.session_state.setdefault("agri_observations", {}).setdefault(key, {})

overview, forecast, batch = st.tabs(["📊 Mes rendements", "🌱 Estimation et conseil", "📁 Analyse CSV"])
with overview:
    st.subheader(f"{culture} · {country}")
    first, second, third = st.columns(3)
    first.metric("Dernier rendement du pays", label_value(float(latest["Value"]), unit), str(int(latest["Year"])))
    second.metric("Années disponibles", f"{history['Year'].nunique()}", f"{int(history['Year'].min())}–{int(latest['Year'])}")
    third.metric("Écart depuis la première année", label_value(float(latest["Value"])-float(history.iloc[0]["Value"]), unit))
    chart = history[["Year", "Value"]].set_index("Year").rename(columns={"Value": "Repère du pays"})
    if observations:
        for year, value in observations.items():
            chart.loc[int(year), "Votre exploitation"] = float(value)
        chart = chart.sort_index()
    st.markdown("#### Évolution des rendements")
    st.line_chart(chart, width="stretch")
    st.markdown("#### Ajouter votre récolte")
    year_col, value_col, button_col = st.columns([1, 1.3, 1])
    own_year = year_col.number_input("Année", min_value=1900, max_value=2100, value=min(int(latest["Year"])+1, 2100), key=f"year-{key}")
    own_yield = value_col.number_input(f"Rendement mesuré ({unit})", min_value=0.0, step=10.0, key=f"yield-{key}")
    if button_col.button("Ajouter à ma courbe", type="primary", key=f"add-{key}"):
        observations[str(int(own_year))] = float(own_yield)
        st.rerun()
    if observations:
        own_rows = [{"Année": int(year), "Votre rendement": label_value(float(value), unit)} for year, value in sorted(observations.items(), key=lambda item: int(item[0]))]
        st.dataframe(pd.DataFrame(own_rows), hide_index=True, width="stretch")

with forecast:
    st.subheader("Préparez votre saison")
    area_col, priority_col = st.columns(2)
    area = area_col.number_input("Surface cultivée (hectares)", min_value=0.01, value=1.0, step=0.1)
    priority = priority_col.selectbox("Votre priorité", list(ADVICE))
    prediction, method = estimate(history)
    st.metric(f"Rendement estimé pour {int(latest['Year'])+1}", label_value(prediction, unit))
    st.caption(method)
    if "/ha" in unit:
        st.metric("Production estimée sur votre surface", label_value(prediction * area, unit.split("/", maxsplit=1)[0]))
    st.success(ADVICE[priority])
    if observations:
        last_own_year = max(int(year) for year in observations)
        last_own = float(observations[str(last_own_year)])
        st.info(f"Écart avec votre dernière récolte saisie : {label_value(prediction-last_own, unit)}.")
    st.caption("Repères : [gestion des risques liés aux pluies – FAO](https://www.fao.org/4/i3084e/i3084e06.pdf) · [lutte intégrée contre les ravageurs – FAO](https://www.fao.org/pest-and-pesticide-management/integrated-pest-management/fao-s-work-on-integrated-pest-management/en)")

with batch:
    st.subheader("Calculer plusieurs rendements")
    st.write("Téléchargez le modèle CSV, ajoutez vos observations puis importez le fichier pour obtenir un résultat par ligne.")
    sample = pd.DataFrame(columns=FEATURES).to_csv(index=False).encode("utf-8")
    st.download_button("Télécharger le modèle CSV", sample, "modele_parcelles_agripredict.csv", "text/csv")
    uploaded = st.file_uploader("Fichier CSV", type=["csv"])
    if uploaded:
        try:
            frame = pd.read_csv(uploaded)
            missing = [name for name in FEATURES if name not in frame.columns]
            if missing:
                st.error("Colonnes manquantes : " + ", ".join(missing))
            else:
                frame[FEATURES] = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
                if frame[FEATURES].isna().any(axis=None):
                    st.error("Corrigez les valeurs manquantes ou non numériques, puis importez le fichier à nouveau.")
                else:
                    output = frame.copy()
                    output["Rendement_estime"] = float("nan")
                    output["Methode"] = ""
                    baselines = pd.read_csv(DATA / "X_train.csv").join(pd.read_csv(DATA / "y_train.csv"))
                    means = baselines.groupby("Item_Code")["Value"].mean().to_dict()
                    for code, indexes in frame.groupby("Item_Code").groups.items():
                        code = int(code)
                        path = MODELS / f"modele_culture_{code}.joblib"
                        if path.exists():
                            output.loc[indexes, "Rendement_estime"] = model_for(code).predict(frame.loc[indexes, FEATURES])
                            output.loc[indexes, "Methode"] = "Modèle de culture"
                        elif float(code) in means:
                            output.loc[indexes, "Rendement_estime"] = means[float(code)]
                            output.loc[indexes, "Methode"] = "Moyenne historique de la culture"
                        else:
                            output.loc[indexes, "Methode"] = "Référence indisponible : code inconnu"
                    st.dataframe(output, hide_index=True, width="stretch")
                    st.download_button("Télécharger les estimations", output.to_csv(index=False).encode("utf-8"), "estimations_agripredict.csv", "text/csv")
        except (OSError, ValueError, TypeError, pd.errors.ParserError) as exc:
            st.error(f"Fichier impossible à analyser : {exc}")
