"""Publie le dépôt courant dans un Hugging Face Space Docker public."""

import argparse
import secrets
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="Identifiant Hugging Face, au format utilisateur/agripredict.")
    args = parser.parse_args()
    if "/" not in args.repo_id:
        parser.error("--repo-id doit être au format utilisateur/nom-du-space.")
    api = HfApi()
    api.create_repo(repo_id=args.repo_id, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
    existing_secrets = api.get_space_secrets(repo_id=args.repo_id)
    if "DJANGO_SECRET_KEY" not in existing_secrets:
        api.add_space_secret(
            repo_id=args.repo_id,
            key="DJANGO_SECRET_KEY",
            value=secrets.token_urlsafe(48),
            description="Clé secrète Django générée par le script de déploiement.",
        )
    api.upload_folder(
        repo_id=args.repo_id,
        repo_type="space",
        folder_path=str(ROOT),
        ignore_patterns=[".git/**", ".venv/**", "__pycache__/**", "*.pyc", "reports/**", "staticfiles/**", "db.sqlite3"],
        commit_message="Déployer AgriPredict",
    )
    print(f"Space publié : https://huggingface.co/spaces/{args.repo_id}")


if __name__ == "__main__":
    main()
