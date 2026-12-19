from pathlib import Path


def read_txt(path: Path) -> str:
    if path.suffix.lower() != ".txt":
        raise ValueError("Поддерживаются только файлы TXT")

    return path.read_text(encoding="utf-8")


def split_sections(text: str) -> list[str]:
    sections = []
    for part in text.split("\n\n"):
        if part.strip():
            sections.append(part.strip("\n"))
    return sections
