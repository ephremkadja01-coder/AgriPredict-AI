"""Évalue les modèles disponibles sur X_test.csv et y_test.csv."""

import argparse
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "Year", "Precip_Moyenne_Region", "Temp_Moyenne_Annuelle_POWER",
    "Rayonnement_Solaire_Moyen", "GWETTOP", "T2M_MAX", "T2M_MIN",
    "WS2M", "PS", "Area_Code", "Item_Code",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models/modeles_cultures_v2")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/evaluation_modeles.csv")
    args = parser.parse_args()
    x = pd.read_csv(args.data_dir / "X_test.csv")
    y = pd.read_csv(args.data_dir / "y_test.csv")
    if len(x) != len(y) or not set(FEATURES).issubset(x.columns) or "Value" not in y:
        parser.error("X_test.csv et y_test.csv doivent avoir le même nombre de lignes et le schéma attendu.")
    rows = []
    for code, indexes in x.groupby("Item_Code").groups.items():
        model_path = args.models_dir / f"modele_culture_{int(code)}.joblib"
        if not model_path.is_file():
            print(f"Culture {int(code)} ignorée : modèle absent.")
            continue
        actual = pd.to_numeric(y.loc[indexes, "Value"], errors="coerce")
        valid = actual.notna()
        if not valid.any():
            continue
        model = joblib.load(model_path)
        predicted = model.predict(x.loc[indexes[valid], FEATURES])
        truth = actual.loc[valid].to_numpy()
        rows.append({
            "Item_Code": int(code),
            "observations_test": len(truth),
            "MAE": mean_absolute_error(truth, predicted),
            "RMSE": mean_squared_error(truth, predicted) ** 0.5,
            "R2": r2_score(truth, predicted) if len(truth) > 1 else float("nan"),
        })
    if not rows:
        parser.error("Aucun modèle disponible ne correspond aux cultures du jeu de test.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = pd.DataFrame(rows).sort_values("Item_Code")
    report.to_csv(args.output, index=False)
    print(f"Évaluation terminée pour {len(report)} modèle(s) : {args.output.resolve()}")
    print(report.to_string(index=False))


if __name__ == "__main__":
    main()
