"""Assemble et publie la version Streamlit d’AgriPredict dans un Space Docker."""

import argparse
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "streamlit_space"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", default="Ephrem-dev01/agripredict", help="Identifiant utilisateur/space")
    args = parser.parse_args()
    if "/" not in args.repo_id:
        parser.error("--repo-id doit être au format utilisateur/nom-du-space.")

    with tempfile.TemporaryDirectory(prefix="agripredict-streamlit-") as temporary:
        bundle = Path(temporary)
        for name in ("app.py", "Dockerfile", "README.md", "requirements.txt"):
            shutil.copy2(APP / name, bundle / name)
        shutil.copytree(APP / ".streamlit", bundle / ".streamlit")
        shutil.copytree(ROOT / "models" / "modeles_cultures_v2", bundle / "models" / "modeles_cultures_v2")
        data = bundle / "data"
        data.mkdir()
        for name in ("yield_prediction_v2.csv", "X_train.csv", "y_train.csv"):
            shutil.copy2(ROOT / "data" / name, data / name)

        api = HfApi()
        api.create_repo(repo_id=args.repo_id, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
        api.upload_folder(
            repo_id=args.repo_id,
            repo_type="space",
            folder_path=str(bundle),
            commit_message="Déployer la version Streamlit d’AgriPredict",
        )
    print(f"Space publié : https://huggingface.co/spaces/{args.repo_id}")


if __name__ == "__main__":
    main()
