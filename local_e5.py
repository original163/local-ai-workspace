"""Локальный запуск модели intfloat/multilingual-e5-small."""

from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "models/e5-small"


class LocalE5:
    def __init__(self, directory: Path = MODEL_DIR):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=512)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )

    def __call__(self, text: str) -> list[float]:
        import numpy as np

        tokens = self.tokenizer.encode(text)
        fields = {
            "input_ids": tokens.ids,
            "attention_mask": tokens.attention_mask,
            "token_type_ids": tokens.type_ids,
        }
        inputs = {
            field.name: np.array([fields[field.name]], dtype=np.int64)
            for field in self.session.get_inputs()
        }
        # Кодируем одну последовательность без дополнения. Векторы нормализует cosine_similarity.
        hidden = self.session.run(["last_hidden_state"], inputs)[0]
        return hidden[0].mean(axis=0).tolist()
