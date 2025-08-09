from __future__ import annotations

"""
CkbPreNormalizer: A lightweight Rasa NLU component that normalizes Sorani text
before tokenization.

Example:
    Input:  "كوردستان ـ ٢٠٢٥ ي"
    Output: "کوردستان 2025 ی"
"""

from typing import Any, Dict, Text

from rasa.shared.nlu.training_data.message import Message
from rasa.engine.graph import ExecutionContext
from rasa.engine.recipes.default_recipe import DefaultV1Recipe
from rasa.engine.storage.resource import Resource
from rasa.engine.storage.storage import ModelStorage
from rasa.nlu.components import Component

from nlp.ckb_normalizer import normalize_ckb


@DefaultV1Recipe.register("CkbPreNormalizer")
class CkbPreNormalizer(Component):
    name = "CkbPreNormalizer"

    def __init__(self, config: Dict[Text, Any] | None = None) -> None:
        super().__init__()
        self._config = config or {}

    @staticmethod
    def get_default_config() -> Dict[Text, Any]:
        return {}

    @classmethod
    def create(
        cls,
        config: Dict[Text, Any],
        model_storage: ModelStorage,
        resource: Resource,
        execution_context: ExecutionContext,
    ) -> "CkbPreNormalizer":
        return cls(config)

    def process(self, message: Message) -> None:
        text = (message.get("text") or "").strip()
        if not text:
            return
        normalized = normalize_ckb(text)
        message.set("text", normalized)


