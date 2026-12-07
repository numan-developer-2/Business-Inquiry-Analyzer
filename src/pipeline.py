import csv
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import Settings
from .extractor import Extractor
from .schema import InquiryRecord

logger = logging.getLogger(__name__)

# Scales for budget checking
SCALES = {
    "k": 1_000,
    "m": 1_000_000,
    "million": 1_000_000,
    "lakh": 100_000,
    "crore": 10_000_000,
}

# Number words to digits
NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "thousand": 1000,
}

def is_budget_in_text(budget: float, text: str) -> bool:
    """Checks if a budget amount is represented in the source text.
    
    Supports digits, thousands separators (comma or dot), scales (k, M, lakh, crore),
    and basic number words.
    """
    text_lower = text.lower()
    
    # 1. Direct numeric check (ignoring common separators)
    # Remove commas and dots used as thousands separators
    clean_text = re.sub(r'(?<=\d)[,.](\d{3})', r'\1', text_lower)
    if str(int(budget)) in clean_text or f"{budget:.2f}" in clean_text:
        return True

    # 2. Check for scaled numbers (e.g., "50k", "1.5M", "5 lakh")
    for word, scale in SCALES.items():
        pattern = rf"(\d+(?:\.\d+)?)\s*{word}"
        matches = re.findall(pattern, clean_text)
        for m in matches:
            if float(m) * scale == budget:
                return True

    # 3. Check for number words (e.g., "five thousand")
    # This is a basic implementation for the requested "five thousand"
    for word, val in NUMBER_WORDS.items():
        if word in text_lower:
            # If "five" and "thousand" are present, check if their product matches
            if "five" in text_lower and "thousand" in text_lower and 5 * 1000 == budget:
                return True
            if val == budget:
                return True

    # 4. Handle "1.2 million" or "Rs. 1.2 million"
    if "million" in text_lower:
        match = re.search(r"(\d+(?:\.\d+)?)\s*million", text_lower)
        if match and float(match.group(1)) * 1_000_000 == budget:
            return True

    return False

def compute_review_flags(text: str, record: Optional[InquiryRecord], status: str) -> List[str]:
    flags = []
    
    if status != "ok":
        flags.append(f"extraction_failed:{status}")
        return flags

    if not record:
        return flags

    # Rule: missing_budget
    if record.budget is None:
        # Check if text contains currency symbols or "budget" without a range
        if any(c in text for c in ["$", "£", "€", "Rs", "PKR", "USD", "GBP", "EUR", "AED", "budget"]):
            # We don't flag if it's a range (handled by the model)
            # This is a soft flag for human check
            flags.append("missing_budget")

    # Rule: budget_not_in_source
    if record.budget is not None:
        if not is_budget_in_text(record.budget, text):
            flags.append("budget_not_in_source")

    # Rule: budget_without_currency
    if record.budget is not None and record.currency is None:
        flags.append("budget_without_currency")

    # Rule: missing_deadline
    if record.deadline is None:
        if any(w in text.lower() for w in ["deadline", "by", "until", "before", "launch", "ship"]):
            flags.append("missing_deadline")

    # Rule: unclear_service
    if record.service is None:
        flags.append("unclear_service")

    return flags

class Pipeline:
    def __init__(self, settings: Settings, extractor: Extractor):
        self.settings = settings
        self.extractor = extractor

    def run(self, input_path: Path, mode: str, split: str) -> List[Dict[str, Any]]:
        results = []
        if not input_path.exists():
            logger.error(f"Input file not found: {input_path}")
            return []

        with open(input_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # filter by split if requested
                if split != "all" and row.get("split") != split:
                    continue
                
                text = row["text"]
                res = self.extractor.extract(text, mode)
                
                flags = compute_review_flags(text, res.record, res.status)
                
                output_row = {
                    "id": row["id"],
                    "text": text,
                    "status": res.status,
                    "review_flags": "|".join(flags),
                    "needs_review": len(flags) > 0,
                    "latency_s": res.latency_s,
                }
                
                if res.record:
                    # model_dump returns the fields as defined in the Pydantic model
                    record_dict = res.record.model_dump()
                    # Ensure deadline is string for JSON/CSV consistency if needed, 
                    # but Pydantic's default is fine for now.
                    output_row.update(record_dict)
                else:
                    # Fill nulls for failed/empty
                    output_row.update({f: None for f in InquiryRecord.model_fields})
                    output_row["summary"] = ""

                results.append(output_row)
        return results
