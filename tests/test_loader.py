from pathlib import Path

import pytest

from loader import load_fragments, load_geodesy_documents, read_txt, split_sections
from models import Fragment


def test_read_txt_preserves_text_and_section_breaks(tmp_path):
    path = tmp_path / "Лесной.txt"
    original = "ГП-042 · Лесной\n\nПолевая бригада\n"
    path.write_bytes(original.encode("utf-8"))

    assert read_txt(path) == original


def test_read_txt_rejects_non_txt_before_opening(tmp_path):
    with pytest.raises(ValueError, match="TXT"):
        read_txt(tmp_path / "questions.md")


def test_split_sections_keeps_each_heading_with_its_body():
    text = "1. Границы\nОписание участка\n\n2. Бригада\nСостав бригады\n"

    assert split_sections(text) == [
        "1. Границы\nОписание участка",
        "2. Бригада\nСостав бригады",
    ]


def test_load_fragments_skips_empty_txt(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("", encoding="utf-8")

    assert load_fragments(path) == []


def test_load_fragments_preserves_source_and_numbers_nonempty_sections(tmp_path):
    path = tmp_path / "Лесной.txt"
    path.write_text("Раздел 1\nТекст\n\n  \n\nРаздел 2\n", encoding="utf-8")

    assert load_fragments(path) == [
        Fragment("Лесной.txt", 1, "Раздел 1\nТекст"),
        Fragment("Лесной.txt", 2, "Раздел 2"),
    ]


def test_load_fragments_rejects_invalid_utf8(tmp_path):
    path = tmp_path / "broken.txt"
    path.write_bytes(b"valid\n\n\xff")

    with pytest.raises(UnicodeDecodeError):
        load_fragments(path)


def test_load_geodesy_documents_preserves_all_eight_sources():
    fragments = load_geodesy_documents()

    assert [(f.file_name, f.number) for f in fragments] == [
        (name, number)
        for name in ("Лесной.txt", "Южный.txt")
        for number in range(1, 5)
    ]
    documents = Path(__file__).resolve().parents[1] / "examples/geodesy/documents"
    for name in ("Лесной.txt", "Южный.txt"):
        original = (documents / name).read_text(encoding="utf-8")
        sections = [f.text for f in fragments if f.file_name == name]
        assert "\n\n".join(sections) == original.rstrip("\n")
