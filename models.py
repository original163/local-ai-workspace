from dataclasses import dataclass


@dataclass(frozen=True)
class Fragment:
    file_name: str
    number: int
    text: str
