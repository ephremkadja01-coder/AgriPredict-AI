"""Publie les modèles v2 dans un dépôt Hugging Face Model public."""

import argparse
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models" / "modeles_cultures_v2"
DEFAULT_REPO = "Ephrem-dev01/agripredict-modeles"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default=DEFAULT_REPO, help="Dépôt Model, au format utilisateur/nom.")
    args = parser.parse_args()
    if "/" not in args.repo_id:
        parser.error("--repo-id doit être au format utilisateur/nom.")

    model_files = list(MODELS.glob("modele_culture_*.joblib"))
    if not model_files or not (MODELS / "metadata.json").is_file():
        parser.error(f"Modèles v2 ou metadata.json introuvables dans {MODELS}.")

    with tempfile.TemporaryDirectory(prefix="agripredict-modeles-") as temporary:
        bundle = Path(temporary)
        folder = bundle / "modeles_cultures_v2"
        folder.mkdir()
        shutil.copy2(MODELS / "README.md", bundle / "README.md")
        shutil.copy2(MODELS / "metadata.json", folder / "metadata.json")
        for source in model_files:
            shutil.copy2(source, folder / source.name)

        api = HfApi()
        api.create_repo(repo_id=args.repo_id, repo_type="model", private=False, exist_ok=True)
        api.upload_folder(
            repo_id=args.repo_id,
            repo_type="model",
            folder_path=str(bundle),
            commit_message="Publier les modèles AgriPredict v2",
        )
    print(f"Modèles publiés : https://huggingface.co/{args.repo_id}")
    print(f"Fichiers envoyés : {len(model_files)} modèles et metadata.json.")


if __name__ == "__main__":
    main()
