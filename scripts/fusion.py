"""Fusionne des rendements et un fichier météo sur le pays et l’année."""

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLIMATE = [
    "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN", "WS2M", "PS",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rendements", type=Path, required=True, help="CSV de rendements avec Area et Year.")
    parser.add_argument("--climat", type=Path, required=True, help="CSV météo avec Area, Year et les 8 variables climatiques.")
    parser.add_argument("--sortie", type=Path, default=ROOT / "data/yield_prediction_v2.csv")
    args = parser.parse_args()
    yields = pd.read_csv(args.rendements)
    climate = pd.read_csv(args.climat)
    for label, frame, columns in (
        ("rendements", yields, {"Area", "Year"}),
        ("climat", climate, {"Area", "Year", *CLIMATE}),
    ):
        missing = sorted(columns - set(frame.columns))
        if missing:
            parser.error(f"Colonnes absentes du fichier {label} : " + ", ".join(missing))
    overlap = sorted(set(CLIMATE) & set(yields.columns))
    if overlap:
        parser.error("Le fichier rendement contient déjà des variables météo : " + ", ".join(overlap))
    if climate.duplicated(["Area", "Year"]).any():
        parser.error("Le fichier météo doit contenir une seule ligne par pays et année.")
    merged = yields.merge(climate[["Area", "Year", *CLIMATE]], on=["Area", "Year"], how="left", validate="many_to_one")
    if merged[CLIMATE].isna().all(axis=1).any():
        count = int(merged[CLIMATE].isna().all(axis=1).sum())
        print(f"Attention : {count} rendement(s) sans observation météo correspondante.")
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(args.sortie, index=False)
    print(f"Fusion terminée : {len(merged)} lignes écrites dans {args.sortie.resolve()}.")


if __name__ == "__main__":
    main()
