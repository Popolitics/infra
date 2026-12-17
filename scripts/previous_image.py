#!/usr/bin/env python3
import argparse
import subprocess
import sys
from pathlib import Path

from rollback_image import find_image, image_tag


def previous_tag(path: Path, image: str) -> str:
    match = find_image(path.read_text(encoding="utf-8"), image)
    if match is None:
        raise ValueError(f"Entree image/newTag introuvable pour {image} dans {path}.")
    current = image_tag(match)
    git_path = path.as_posix()
    history = subprocess.run(
        ["git", "log", "--first-parent", "--full-history", "--diff-filter=AM", "--format=%H", "--", git_path],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    for revision in history.stdout.splitlines():
        historical = subprocess.run(
            ["git", "show", f"{revision}:{git_path}"],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        match = find_image(historical.stdout, image)
        if match is None:
            print(f"Aucun tag explicite pour {image} dans {revision[:12]}.", file=sys.stderr)
            continue
        tag = image_tag(match)
        if tag != current:
            return tag
    raise ValueError(f"Aucun tag precedent different de {current} trouve pour {image} dans {path}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Trouver le tag precedent dans l'historique Git.")
    parser.add_argument("path", type=Path)
    parser.add_argument("image")
    args = parser.parse_args()
    try:
        print(previous_tag(args.path, args.image))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        detail = (error.stderr.strip() or str(error)) if isinstance(error, subprocess.CalledProcessError) else str(error)
        print(f"Erreur : {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
