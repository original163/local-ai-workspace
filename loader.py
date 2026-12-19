from pathlib import Path


def read_txt(path: Path) -> str:
    if path.suffix.lower() != ".txt":
        raise ValueError("Поддерживаются только файлы TXT")

    return path.read_text(encoding="utf-8")
