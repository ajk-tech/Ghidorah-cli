from __future__ import annotations
import threading
from pathlib import Path
from typing import Iterator, Any
from agentcli.config import get_config


class ModelManager:
    _instance: "ModelManager | None" = None
    _lock = threading.Lock()

    def __new__(cls) -> "ModelManager":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._model = None
                cls._instance._loaded = False
        return cls._instance

    def _load(self) -> None:
        if self._loaded:
            return
        try:
            from llama_cpp import Llama  # type: ignore
        except ImportError as e:
            raise RuntimeError("llama-cpp-python not installed. Run: pip install llama-cpp-python") from e

        cfg = get_config()["model"]
        model_path = Path(cfg["path"])
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}\n"
                "Download: https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF"
            )

        self._model = Llama(
            model_path=str(model_path),
            n_ctx=cfg.get("context_size", 4096),
            n_threads=cfg.get("threads", 4),
            n_gpu_layers=cfg.get("gpu_layers", 0),
            verbose=False,
        )
        self._loaded = True

    def generate(self, prompt: str, **kwargs: Any) -> str:
        self._load()
        cfg = get_config()["model"]
        result = self._model(
            prompt,
            max_tokens=kwargs.get("max_tokens", cfg.get("max_tokens", 512)),
            temperature=kwargs.get("temperature", cfg.get("temperature", 0.2)),
            top_p=kwargs.get("top_p", cfg.get("top_p", 0.9)),
            repeat_penalty=kwargs.get("repeat_penalty", cfg.get("repeat_penalty", 1.1)),
            stop=kwargs.get("stop", ["<|eot_id|>", "Observation:", "Human:", "User:"]),
        )
        return result["choices"][0]["text"].strip()

    def stream(self, prompt: str, **kwargs: Any) -> Iterator[str]:
        self._load()
        cfg = get_config()["model"]
        stream = self._model(
            prompt,
            max_tokens=kwargs.get("max_tokens", cfg.get("max_tokens", 512)),
            temperature=kwargs.get("temperature", cfg.get("temperature", 0.2)),
            top_p=kwargs.get("top_p", cfg.get("top_p", 0.9)),
            repeat_penalty=kwargs.get("repeat_penalty", cfg.get("repeat_penalty", 1.1)),
            stop=kwargs.get("stop", ["<|eot_id|>", "Observation:", "Human:", "User:"]),
            stream=True,
        )
        for chunk in stream:
            token = chunk["choices"][0]["text"]
            if token:
                yield token

    def chat(self, messages: list[dict], **kwargs: Any) -> str:
        """Chat completion using llama_cpp's create_chat_completion."""
        self._load()
        cfg = get_config()["model"]
        result = self._model.create_chat_completion(
            messages=messages,
            max_tokens=kwargs.get("max_tokens", cfg.get("max_tokens", 512)),
            temperature=kwargs.get("temperature", cfg.get("temperature", 0.2)),
            top_p=kwargs.get("top_p", cfg.get("top_p", 0.9)),
            repeat_penalty=kwargs.get("repeat_penalty", cfg.get("repeat_penalty", 1.1)),
            stop=kwargs.get("stop", ["<|eot_id|>"]),
        )
        return result["choices"][0]["message"]["content"].strip()

    def chat_stream(self, messages: list[dict], **kwargs: Any) -> Iterator[str]:
        self._load()
        cfg = get_config()["model"]
        stream = self._model.create_chat_completion(
            messages=messages,
            max_tokens=kwargs.get("max_tokens", cfg.get("max_tokens", 512)),
            temperature=kwargs.get("temperature", cfg.get("temperature", 0.2)),
            top_p=kwargs.get("top_p", cfg.get("top_p", 0.9)),
            repeat_penalty=kwargs.get("repeat_penalty", cfg.get("repeat_penalty", 1.1)),
            stop=kwargs.get("stop", ["<|eot_id|>"]),
            stream=True,
        )
        for chunk in stream:
            delta = chunk["choices"][0]["delta"].get("content", "")
            if delta:
                yield delta

    @property
    def loaded(self) -> bool:
        return self._loaded


def get_model() -> ModelManager:
    return ModelManager()
