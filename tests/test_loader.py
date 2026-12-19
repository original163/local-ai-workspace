import pytest

from loader import read_txt, split_sections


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
