"""AgriPredict : tableau de bord agricole et estimation à partir des données disponibles."""

from pathlib import Path

import joblib
import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MODELS = ROOT / "models" / "modeles_cultures"
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]
CLIMATE = FEATURES[1:9]
LABELS = {
    "Precip_Moyenne_Region": "Pluie moyenne (mm)",
    "Temp_Moyenne_Annuelle_POWER": "Température moyenne (°C)",
    "Rayonnement_Solaire_Moyen": "Rayonnement solaire",
    "GWETTOP": "Humidité du sol",
    "T2M_MAX": "Température maximale (°C)",
    "T2M_MIN": "Température minimale (°C)",
    "WS2M": "Vent à 2 m (m/s)",
    "PS": "Pression de surface",
}


@st.cache_data(show_spinner="Préparation du tableau de bord…")
def load_data():
    path = DATA / "yield_prediction_v2.csv"
    frame = pd.read_csv(path)
    needed = ["Area", "Item", "Year", "Element", "Unit", "Value", *CLIMATE]
    missing = sorted(set(needed) - set(frame.columns))
    if missing:
        raise ValueError("Colonnes absentes du jeu de données : " + ", ".join(missing))
    frame = frame.loc[frame["Element"].eq("Yield")].copy()
    frame["Year"] = pd.to_numeric(frame["Year"], errors="coerce")
    frame["Value"] = pd.to_numeric(frame["Value"], errors="coerce")
    for col in CLIMATE:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    return frame.dropna(subset=["Area", "Item", "Year", "Value"])


@st.cache_data(show_spinner=False)
def load_training_crosswalk():
    """Relie les codes internes aux libellés via les lignes source utilisées à l’entraînement."""
    x = pd.read_csv(DATA / "X_train.csv")
    y = pd.read_csv(DATA / "y_train.csv")
    source = pd.read_csv(DATA / "yield_prediction_v2.csv")
    source = source.loc[source["Element"].eq("Yield")].copy()
    if len(x) != len(y):
        return pd.DataFrame()
    train = x.copy()
    train["Value"] = pd.to_numeric(y["Value"], errors="coerce")
    key_columns = ["Year", *CLIMATE, "Value"]
    for col in key_columns:
        train[col] = pd.to_numeric(train[col], errors="coerce").round(6)
        source[col] = pd.to_numeric(source[col], errors="coerce").round(6)
    source = source.dropna(subset=key_columns + ["Area", "Item"])
    return train.merge(source[key_columns + ["Area", "Item"]].drop_duplicates(), on=key_columns, how="inner")


@st.cache_resource(show_spinner=False)
def load_model(code: int):
    path = MODELS / f"modele_culture_{code}.joblib"
    if not path.is_file():
        raise FileNotFoundError(f"Le modèle {path.name} n’est pas disponible.")
    return joblib.load(path)


def format_value(value: float, unit: str) -> str:
    return f"{value:,.1f} {unit}".replace(",", " ")


st.set_page_config(page_title="AgriPredict | Conseils de récolte", page_icon="🌾", layout="wide")
st.markdown("""
<style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    [data-testid="stMetric"] {background:#f3f7ef; border:1px solid #e2ebdc; padding:1rem; border-radius:14px;}
    .intro {padding:1.2rem 1.4rem; border-radius:16px; background:linear-gradient(110deg,#eff6e9,#f7f8f1); margin:1rem 0 1.5rem;}
</style>
""", unsafe_allow_html=True)

st.title("🌾 AgriPredict")
st.markdown('<div class="intro"><b>Comprendre les récoltes passées et préparer la prochaine saison.</b><br>Choisissez une culture et un pays : les données agricoles disponibles s’affichent automatiquement, sans saisie de mesures climatiques.</div>', unsafe_allow_html=True)

try:
    data = load_data()
except (OSError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Impossible de lire les données agricoles : {exc}")
    st.stop()

if data.empty:
    st.error("Aucune observation de rendement exploitable n’a été trouvée dans le jeu de données.")
    st.stop()

with st.sidebar:
    st.header("Choisir une culture")
    cultures = sorted(data["Item"].dropna().unique().tolist())
    culture = st.selectbox("Que cultivez-vous ?", cultures)
    countries = sorted(data.loc[data["Item"].eq(culture), "Area"].dropna().unique().tolist())
    pays = st.selectbox("Dans quel pays ?", countries)
    st.caption("Les données disponibles sont des observations agrégées par pays, culture et année.")

selection = data.loc[data["Item"].eq(culture) & data["Area"].eq(pays)].sort_values("Year")
last = selection.iloc[-1]
unit = str(last["Unit"])
first_year, last_year = int(selection["Year"].min()), int(last["Year"])

overview, recommendation, bulk = st.tabs(["📊 Ma culture", "🌱 Estimation de la saison", "📁 Plusieurs parcelles"])

with overview:
    st.subheader(f"{culture} · {pays}")
    a, b, c = st.columns(3)
    a.metric("Dernier rendement observé", format_value(float(last["Value"]), unit), str(last_year))
    b.metric("Années de données", f"{selection['Year'].nunique()}", f"{first_year}–{last_year}")
    variation = float(last["Value"]) - float(selection.iloc[0]["Value"])
    c.metric("Écart depuis la première année", format_value(variation, unit))

    st.markdown("#### Évolution du rendement")
    chart = selection[["Year", "Value"]].set_index("Year").rename(columns={"Value": f"Rendement ({unit})"})
    st.line_chart(chart, use_container_width=True)
    st.markdown("#### Dernières observations")
    st.dataframe(selection[["Year", "Value", "Unit"]].sort_values("Year", ascending=False).head(8).rename(columns={"Year": "Année", "Value": "Rendement", "Unit": "Unité"}), hide_index=True, use_container_width=True)

    climate_cols = [column for column in CLIMATE if pd.notna(last[column])]
    if climate_cols:
        st.markdown("#### Conditions climatiques observées la dernière année")
        climate_table = pd.DataFrame({"Indicateur": [LABELS[col] for col in climate_cols], "Valeur observée": [round(float(last[col]), 2) for col in climate_cols]})
        st.dataframe(climate_table, hide_index=True, use_container_width=True)

with recommendation:
    st.subheader("Une estimation basée sur vos dernières observations")
    st.write(f"Pour **{culture}** au **{pays}**, AgriPredict reprend les dernières conditions climatiques observées ({last_year}) et estime le rendement de l’année suivante.")
    st.info("Cette estimation suppose que les conditions climatiques restent comparables à la dernière année observée. Elle ne constitue pas une prévision météo.")
    crosswalk = load_training_crosswalk()
    codes = sorted(int(path.stem.removeprefix("modele_culture_")) for path in MODELS.glob("modele_culture_*.joblib"))
    matches = crosswalk.loc[crosswalk["Item"].eq(culture) & crosswalk["Area"].eq(pays)] if not crosswalk.empty else crosswalk
    pairs = matches[["Item_Code", "Area_Code"]].drop_duplicates() if not matches.empty else pd.DataFrame()
    available = pairs.loc[pairs["Item_Code"].astype(int).isin(codes)] if not pairs.empty else pairs
    if len(available) == 1 and all(pd.notna(last[col]) for col in CLIMATE):
        item_code, area_code = (int(available.iloc[0][key]) for key in ("Item_Code", "Area_Code"))
        row = {"Year": last_year + 1, **{col: float(last[col]) for col in CLIMATE}, "Area_Code": area_code, "Item_Code": item_code}
        try:
            prediction = float(load_model(item_code).predict(pd.DataFrame([[row[key] for key in FEATURES]], columns=FEATURES))[0])
            st.metric(f"Rendement estimé pour {last_year + 1}", format_value(prediction, unit))
            st.caption(f"Modèle associé à cette culture · référence climatique : {last_year} · dernière valeur observée : {format_value(float(last['Value']), unit)}")
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            st.error(f"Le modèle n’a pas pu produire cette estimation : {exc}")
    else:
        st.warning("Les données de ce couple culture/pays ne permettent pas de relier sans ambiguïté un modèle entraîné. Consultez les rendements historiques ci-dessus.")

with bulk:
    st.subheader("Analyser un fichier de données")
    st.write("Pour les conseillers et équipes techniques : importez un CSV contenant les variables d’entrée du modèle. Chaque ligne représente une observation à estimer ; le modèle reste entraîné sur des données agrégées et n’a pas été validé pour des mesures propres à une parcelle.")
    sample = pd.DataFrame(columns=FEATURES)
    st.download_button("Télécharger le modèle CSV", sample.to_csv(index=False).encode("utf-8"), "modele_parcelles_agripredict.csv", "text/csv")
    upload = st.file_uploader("Déposer un fichier CSV de parcelles", type=["csv"])
    if upload is not None:
        try:
            batch = pd.read_csv(upload)
            missing = [col for col in FEATURES if col not in batch.columns]
            if missing:
                st.error("Colonnes manquantes : " + ", ".join(missing))
            elif batch.empty:
                st.warning("Le fichier ne contient aucune parcelle.")
            else:
                batch[FEATURES] = batch[FEATURES].apply(pd.to_numeric, errors="coerce")
                invalid = batch[FEATURES].isna().any(axis=1)
                if invalid.any():
                    st.error(f"{int(invalid.sum())} ligne(s) comportent une valeur absente ou non numérique. Corrigez le fichier puis importez-le à nouveau.")
                else:
                    results = batch.copy()
                    results["Rendement_estime"] = float("nan")
                    for code, indexes in batch.groupby("Item_Code").groups.items():
                        model = load_model(int(code))
                        results.loc[indexes, "Rendement_estime"] = model.predict(batch.loc[indexes, FEATURES])
                    st.success(f"{len(results)} parcelle(s) analysée(s).")
                    st.dataframe(results, hide_index=True, use_container_width=True)
                    st.download_button("Télécharger les estimations", results.to_csv(index=False).encode("utf-8"), "estimations_agripredict.csv", "text/csv")
        except (OSError, ValueError, TypeError, AttributeError, pd.errors.ParserError) as exc:
            st.error(f"Analyse du fichier impossible : {exc}")

st.divider()
st.caption("Source : jeu de données local `yield_prediction_v2.csv` et modèles fournis avec le projet. Les résultats sont agrégés par pays et culture ; ils ne décrivent pas directement le rendement d’une exploitation individuelle.")
