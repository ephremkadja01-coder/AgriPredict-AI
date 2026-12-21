"""Prépare un jeu de rendement puis produit une séparation apprentissage/test stable."""

import argparse
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split


ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/yield_prediction_v2.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 0 < args.test_size < 1:
        parser.error("--test-size doit être strictement compris entre 0 et 1.")

    source = pd.read_csv(args.source)
    required = {"Element", "Value", "Area", "Item", "Year", *FEATURES[1:9]}
    missing = sorted(required - set(source.columns))
    if missing:
        parser.error("Colonnes absentes de la source : " + ", ".join(missing))
    data = source.loc[source["Element"].eq("Yield")].copy()
    data["Area_Code"] = pd.Categorical(data["Area"]).codes
    data["Item_Code"] = pd.Categorical(data["Item"]).codes
    data = data[FEATURES + ["Value"]]
    for column in FEATURES + ["Value"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.replace([float("inf"), float("-inf")], float("nan")).dropna()
    if len(data) < 2:
        parser.error("Il faut au moins deux observations complètes de rendement.")

    train, test = train_test_split(data, test_size=args.test_size, random_state=args.seed, shuffle=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    train[FEATURES].to_csv(args.output_dir / "X_train.csv", index=False)
    train[["Value"]].to_csv(args.output_dir / "y_train.csv", index=False)
    test[FEATURES].to_csv(args.output_dir / "X_test.csv", index=False)
    test[["Value"]].to_csv(args.output_dir / "y_test.csv", index=False)
    print(f"Séparation créée : {len(train)} lignes apprentissage, {len(test)} test.")
    print(f"Fichiers écrits dans {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
