"""Compare browser screenshots with the last successful run on the default branch."""
import argparse
from pathlib import Path

from PIL import Image, ImageChops


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    output = args.current / "visual-diff"
    output.mkdir(parents=True, exist_ok=True)
    lines = ["## Visueller Vergleich", "", "| Aufnahme | Ergebnis |", "|---|---|"]
    for shot in sorted(args.current.glob("*-*.png")):
        previous = args.baseline / shot.name
        if not previous.is_file():
            lines.append(f"| {shot.name} | Neue Aufnahme |")
            continue
        with Image.open(previous) as old, Image.open(shot) as new:
            if old.size != new.size:
                lines.append(f"| {shot.name} | Maße geändert · {old.width}×{old.height} → {new.width}×{new.height} |")
                continue
            diff = ImageChops.difference(old.convert("RGB"), new.convert("RGB"))
            if not diff.getbbox():
                lines.append(f"| {shot.name} | Identisch |")
                continue
            red, green, blue = diff.split()
            mask = ImageChops.lighter(ImageChops.lighter(red, green), blue)
            changed = 100 * (new.width * new.height - mask.histogram()[0]) / (new.width * new.height)
            diff.save(output / shot.name)
            lines.append(f"| {shot.name} | {changed:.2f} % geänderte Pixel · Differenzbild im Artefakt |")
    (output / "comparison.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
