from dataclasses import FrozenInstanceError

import pytest

from models import Fragment


def test_fragment_preserves_source_and_original_text():
    text = "ГП-042 · Лесной · 2. Полевая бригада"
    fragment = Fragment(file_name="Лесной.txt", number=2, text=text)

    assert fragment.file_name == "Лесной.txt"
    assert fragment.number == 2
    assert fragment.text == text

    with pytest.raises(FrozenInstanceError):
        fragment.file_name = "Южный.txt"
