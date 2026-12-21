"""Entraîne de façon reproductible un Random Forest par code de culture."""

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "models/modeles_cultures_v2")
    parser.add_argument("--trees", type=int, default=200)
    parser.add_argument("--min-samples", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.trees < 1 or args.min_samples < 2:
        parser.error("--trees doit être supérieur à zéro et --min-samples au moins égal à 2.")

    x = pd.read_csv(args.data_dir / "X_train.csv")
    y = pd.read_csv(args.data_dir / "y_train.csv")
    if len(x) != len(y) or not set(FEATURES).issubset(x.columns) or "Value" not in y:
        parser.error("X_train.csv et y_train.csv doivent avoir le même nombre de lignes et le schéma attendu.")
    data = x[FEATURES].copy()
    data["Value"] = pd.to_numeric(y["Value"], errors="coerce")
    data = data.apply(pd.to_numeric, errors="coerce").dropna()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    trained_models = []
    for code, group in data.groupby("Item_Code", sort=True):
        if len(group) < args.min_samples:
            print(f"Culture {int(code)} ignorée : {len(group)} observations (minimum : {args.min_samples}).")
            continue
        model = RandomForestRegressor(n_estimators=args.trees, random_state=args.seed, n_jobs=-1)
        model.fit(group[FEATURES], group["Value"])
        output = args.output_dir / f"modele_culture_{int(code)}.joblib"
        joblib.dump(model, output, compress=3)
        count += 1
        trained_models.append({"Item_Code": int(code), "observations_entrainement": len(group)})
        print(f"Culture {int(code)} : {len(group)} observations → {output.name}")
    metadata = {
        "version_schema": 2,
        "estimateur": "RandomForestRegressor",
        "version_scikit_learn": sklearn.__version__,
        "variables": FEATURES,
        "cible": "Value",
        "nombre_arbres": args.trees,
        "graine_aleatoire": args.seed,
        "minimum_observations_par_culture": args.min_samples,
        "modeles": trained_models,
    }
    (args.output_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Entraînement terminé : {count} modèle(s) écrit(s) dans {args.output_dir.resolve()}.")


if __name__ == "__main__":
    main()
