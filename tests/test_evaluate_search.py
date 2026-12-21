import evaluate_search
import local_e5


def test_benchmark_compares_both_methods_on_five_questions(monkeypatch, capsys):
    encoded = []

    def encode(text):
        encoded.append(text)
        return [1.0, 0.0]

    monkeypatch.setattr(local_e5, "LocalE5", lambda: encode)
    evaluate_search.benchmark()
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[:2] for line in lines[1:]] == [
        [f"Q{number}", method] for number in range(1, 6) for method in ("Слова", "E5")
    ]
    assert sum(text.startswith("passage: ") for text in encoded) == 8
    assert len({text for text in encoded if text.startswith("query: ")}) == 5
