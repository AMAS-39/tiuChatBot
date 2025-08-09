from __future__ import annotations

from typing import Any, Dict, Text

from rasa_sdk import Tracker
from rasa_sdk.events import EventType
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.types import DomainDict
from rasa_sdk.forms import FormValidationAction

from nlp.ckb_normalizer import normalize_ckb
import json


def _load_departments() -> set[str]:
    try:
        with open("TIU_Remaining_Faculties_Detailed.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        return {d.get("department", "").strip().lower() for d in data if d.get("department")}
    except Exception:
        return set()


DEPARTMENTS = _load_departments()


class ValidateRecommendForm(FormValidationAction):
    def name(self) -> Text:
        return "validate_recommend_form"

    def validate_grade_avg(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        try:
            value = float(str(slot_value).strip())
        except Exception:
            dispatcher.utter_message(text="Invalid grade. Please enter a number between 0 and 100. / تکایە نمرەیەک لە نێوان ٠ تا ١٠٠ داخل بکە.")
            return {"grade_avg": None}
        if value < 0 or value > 100:
            dispatcher.utter_message(text="Grade must be 0–100. / نمرە دەبێت لە نێوان ٠ تا ١٠٠ بێت.")
            return {"grade_avg": None}
        return {"grade_avg": value}

    def validate_department(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        value = normalize_ckb(str(slot_value or "")).lower()
        if value not in DEPARTMENTS:
            dispatcher.utter_message(text="Unknown department. Please choose a valid one. / به‌شەکە ناسراو نیە، تکایە یه‌کێکی دروست هەڵبژێرە.")
            return {"department": None}
        return {"department": slot_value}

    def validate_language_pref(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: DomainDict,
    ) -> Dict[Text, Any]:
        value = str(slot_value or "").strip().lower()
        allowed = {"ckb", "en"}
        if value not in allowed:
            dispatcher.utter_message(text="Language must be 'ckb' or 'en'. / زمان دەبێت 'ckb' یان 'en' بێت.")
            return {"language_pref": None}
        return {"language_pref": value}


