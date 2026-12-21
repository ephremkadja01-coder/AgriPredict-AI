"""Entraîne de façon reproductible un Random Forest par code de culture."""

import argparse
from pathlib import Path

import joblib
import pandas as pd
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
    parser.add_argument("--output-dir", type=Path, default=ROOT / "models/modeles_cultures")
    parser.add_argument("--trees", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.trees < 1:
        parser.error("--trees doit être supérieur à zéro.")

    x = pd.read_csv(args.data_dir / "X_train.csv")
    y = pd.read_csv(args.data_dir / "y_train.csv")
    if len(x) != len(y) or not set(FEATURES).issubset(x.columns) or "Value" not in y:
        parser.error("X_train.csv et y_train.csv doivent avoir le même nombre de lignes et le schéma attendu.")
    data = x[FEATURES].copy()
    data["Value"] = pd.to_numeric(y["Value"], errors="coerce")
    data = data.apply(pd.to_numeric, errors="coerce").dropna()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for code, group in data.groupby("Item_Code", sort=True):
        if len(group) < 2:
            print(f"Culture {int(code)} ignorée : moins de deux observations.")
            continue
        model = RandomForestRegressor(n_estimators=args.trees, random_state=args.seed, n_jobs=-1)
        model.fit(group[FEATURES], group["Value"])
        output = args.output_dir / f"modele_culture_{int(code)}.joblib"
        joblib.dump(model, output, compress=3)
        count += 1
        print(f"Culture {int(code)} : {len(group)} observations → {output.name}")
    print(f"Entraînement terminé : {count} modèle(s) écrit(s) dans {args.output_dir.resolve()}.")


if __name__ == "__main__":
    main()
