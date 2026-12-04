"""Build the preproduction archive: manifest and exported images.

Usage: python scripts/build_preproduction.py
Requires: pillow.

Reads the art folders in ../2. Arte, writes src/data/preproduction.json and
public/preproduccion/<id>-thumb.(jpg|webp) and <id>.(jpg|webp).
Sketches get their paper whitened (same levels as export_sketch_white.py);
textures keep their transparency as WebP.
"""

from pathlib import Path
import json
import re
import unicodedata

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT.parent / "2. Arte"
OUT = ROOT / "public" / "preproduccion"
MANIFEST = ROOT / "src" / "data" / "preproduction.json"
IMAGE = {".jpg", ".jpeg", ".png"}

# Fixes for names as they come from the art folders.
WORDS = {
    "angustin": "Agustín", "angustín": "Agustín", "simon": "Simón", "panoptico": "Panóptico",
    "sombreron": "Sombrerón", "craneos": "Cráneos", "craneo": "Cráneo", "marbol": "Mármol",
    "maria": "María", "lampara": "Lámpara", "esqueletica": "Esquelética", "femur": "Fémur",
    "pb": "Plaza de Bolívar", "sa": "San Agustín", "sf": "San Francisco", "pz": "Pozo de Donato",
    "cz": "Cojines del Zaque", "bolivas": "Bolívar", "enegia": "energía", "telarañas": "Telarañas",
    "cristo": "Cristo", "int": "interior", "ext": "exterior", "arbol": "Árbol", "gr01": "grande 1",
    "gr02": "grande 2", "desing": "", "bocetoo": "", "concept": "", "tunel": "Túnel",
    "estanteria": "Estantería", "jesus": "Jesús", "caido": "caído", "magicos": "mágicos",
    "vertebras": "Vértebras", "manoesqueletica": "Mano esquelética", "noah": "Noah", "zaque": "Zaque",
    "del": "del", "de": "de", "y": "y", "con": "con", "sin": "sin", "que": "que",
}
DROP = re.compile(
    r"(?i)\b(by ?angie ?murcia|by valentina ochoa|by daniela mediorreal|by angie murcia|valentina ochoa1?|"
    r"concept ?art|conceptart|bocetos?|bosquejo|correcci[oó]n|decoraci[oó]n|"
    r"lighting art)\b"
)


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


TITLES = {"EspantoDelPanoptico-Boceto 1-Valentina Ochoa1": "Espanto del Panóptico", "espanto bosquejo": "Espanto del Panóptico, bosquejo"}


def title_from(path: Path) -> str:
    if path.stem in TITLES:
        return TITLES[path.stem]
    name = path.stem
    name = re.sub(r"^(dec|prop|nat|arq)_", "", name)
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)  # SimónByAngie -> Simón By Angie
    name = re.sub(r"(?<=[a-z])(?=\d)", " ", name)  # Libro1 -> Libro 1
    name = re.sub(r"\(ver\.(\d)\)", r"versión ", name)
    name = re.sub(r"0(\d)", r"", name)
    name = DROP.sub(" ", name.replace("_", " "))
    name = re.sub(r"\s*-\s*\d*\s*-?\s*$", "", name)
    words = []
    for word in re.split(r"\s+", name.strip(" -")):
        if not word:
            continue
        fixed = WORDS.get(word.lower(), word)
        if fixed:
            words.append(fixed)
    text = " ".join(words).strip(" -")
    text = re.sub(r"\s+", " ", text)
    return text[:1].upper() + text[1:]


def files(folder: str) -> list[Path]:
    return sorted(p for p in (ART / folder).iterdir() if p.suffix.lower() in IMAGE)


def entry(section: str, prefix: str, path: Path, alt: str, title: str | None = None) -> dict:
    title = title or title_from(path)
    return {
        "id": f"{prefix}-{slug(title)}",
        "section": section,
        "title": title,
        "alt": f"{alt} {title}".strip(),
        "source": path.relative_to(ART).as_posix(),
    }


def manifest() -> list[dict]:
    items: list[dict] = []
    # Bocetos: personajes, planos de escenarios (antes en concept art) y escenarios y props.
    for path in files("2. Bocetos/Personajes"):
        items.append(entry("bocetos", "boceto", path, "Boceto:"))
    for path in files("3. Concept Art/2. Escenarios"):
        items.append(entry("bocetos", "plano", path, "Planos de escenario:"))
    for path in files("2. Bocetos/Escenarios y Props"):
        items.append(entry("bocetos", "boceto", path, "Boceto:"))
    # Concept art: todos los personajes, incluidas manos de la pared, mano peluda y perro.
    for folder in sorted((ART / "3. Concept Art/1. Personajes").iterdir()):
        for path in files(folder.relative_to(ART).as_posix()):
            items.append(entry("concepto", "concepto", path, "Arte conceptual:"))
    for path in files("3. Concept Art/4. LIGHTING ART"):
        if "póster" in path.stem.lower():
            continue
        items.append(entry("iluminacion", "luz", path, "Estudio de iluminación:"))
    for path in files("Set de Color"):
        title = path.stem.replace("Set de color-", "").replace("Paleta de Colores UMBRÍO", "Paleta de Umbrío")
        title = title.replace(" #0", " ")
        items.append(entry("color", "color", path, "Set de color:", title))
    for path in files("5. Texturizado"):
        if "(off)" in path.stem:
            continue
        items.append(entry("texturas", "textura", path, "Textura:"))

    seen: dict[str, int] = {}
    for item in items:  # títulos repetidos: se numeran
        count = seen.get(item["id"], 0) + 1
        seen[item["id"]] = count
        if count > 1:
            item["id"] += f"-{count}"
            item["title"] += f" {count}"
            item["alt"] += f" {count}"
    return items


def whiten(image: Image.Image) -> Image.Image:
    histogram = image.convert("L").histogram()
    total = sum(histogram)

    def percentile(fraction: float) -> int:
        running = 0
        for level, count in enumerate(histogram):
            running += count
            if running >= total * fraction:
                return level
        return 255

    paper, ink = percentile(0.80) - 6, percentile(0.01)
    span = max(paper - ink, 1)
    lut = [int(255 * min(max((v - ink) / span, 0), 1)) for v in range(256)]
    return image.point(lut * 3)


def export(item: dict) -> None:
    source = Image.open(ART / item["source"])
    texture = item["section"] == "texturas"
    image = source.convert("RGBA" if texture else "RGB")
    if item["section"] == "bocetos":
        image = whiten(image)
    for suffix, width in (("-thumb", 720), ("", 1800)):
        copy = image.copy()
        copy.thumbnail((width, width * 2), Image.LANCZOS)
        if texture:
            copy.save(OUT / f"{item['id']}{suffix}.webp", "WEBP", quality=82, method=5)
        else:
            copy.save(OUT / f"{item['id']}{suffix}.jpg", "JPEG", quality=80 if suffix else 84, optimize=True, progressive=True)


def main() -> None:
    items = manifest()
    keep = {"storyboard", "storyboard-umbrio.pdf"}
    for stale in OUT.iterdir():
        if stale.name not in keep and stale.is_file():
            stale.unlink()
    for item in items:
        export(item)
        print(item["section"], item["id"], "|", item["title"])
    lines = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in items)
    MANIFEST.write_text(f"[\n{lines}\n]\n", encoding="utf-8")
    print(len(items), "images")


if __name__ == "__main__":
    main()
