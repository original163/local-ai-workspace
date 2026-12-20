from pathlib import Path

from models import Fragment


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


def load_fragments(path: Path) -> list[Fragment]:
    sections = split_sections(read_txt(path))
    return [
        Fragment(file_name=path.name, number=number, text=section)
        for number, section in enumerate(sections, start=1)
    ]


def load_geodesy_documents() -> list[Fragment]:
    documents = Path(__file__).resolve().parent / "examples/geodesy/documents"
    fragments = []
    for path in sorted(documents.glob("*.txt")):
        fragments.extend(load_fragments(path))
    return fragments
