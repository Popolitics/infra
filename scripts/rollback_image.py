#!/usr/bin/env python3
import argparse
import re
import sys
from pathlib import Path


TAG_PATTERN = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}\Z")


def find_image(content: str, image: str):
    pattern = re.compile(
        rf"(?m)^(?P<name>[ \t]*-[ \t]+name:[ \t]*{re.escape(image)}[ \t]*\r?\n)"
        r"(?P<tag>[ \t]+newTag:[ \t]*)(?P<value>[^ \t\r\n#]+)"
        r"(?P<end>[ \t]*(?:\#[^\r\n]*)?\r?$)"
    )
    matches = list(pattern.finditer(content))
    if len(matches) > 1:
        raise ValueError(f"Plusieurs entrees image/newTag trouvees pour {image}.")
    return matches[0] if matches else None


def image_tag(match) -> str:
    current = match.group("value")
    tag = current.strip("\"'")
    if not TAG_PATTERN.fullmatch(tag):
        raise ValueError(f"Tag Docker invalide : {tag}")
    return tag


def update_image(path: Path, image: str, tag: str) -> bool:
    if not TAG_PATTERN.fullmatch(tag):
        raise ValueError(f"Tag Docker invalide : {tag}")

    with path.open(encoding="utf-8", newline="") as file:
        content = file.read()
    match = find_image(content, image)
    if match is None:
        raise ValueError(f"Entree image/newTag introuvable pour {image} dans {path}.")
    current = match.group("value")
    if image_tag(match) == tag:
        return False
    quote = current[0] if current[0] in "\"'" and current[-1] == current[0] else ""
    replacement = f"{match.group('name')}{match.group('tag')}{quote}{tag}{quote}{match.group('end')}"
    updated = content[: match.start()] + replacement + content[match.end() :]
    with path.open("w", encoding="utf-8", newline="") as file:
        file.write(updated)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Mettre a jour un tag d'image dans un overlay.")
    parser.add_argument("path", type=Path)
    parser.add_argument("image")
    parser.add_argument("tag")
    args = parser.parse_args()
    try:
        changed = update_image(args.path, args.image, args.tag)
    except (OSError, ValueError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1
    print("Tag mis a jour." if changed else "Tag deja configure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
