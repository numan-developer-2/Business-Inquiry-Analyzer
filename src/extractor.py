import hashlib
import json
import logging
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional

from google.genai import Client
from google.genai.types import GenerateContentConfig

from .config import Settings, build_http_options
from .prompts import PROMPT_VERSION, get_prompt
from .schema import InquiryRecord

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class ExtractionResult:
    record: Optional[InquiryRecord]
    status: str  # ok, empty_input, bad_json, schema_invalid, provider_error
    error: Optional[str] = None
    latency_s: float = 0.0
    raw: Optional[str] = None

class Extractor:
    def __init__(self, settings: Settings, cache_dir: Path, no_cache: bool = False):
        self.settings = settings
        self.client = Client(api_key=settings.api_key, http_options=build_http_options())
        self.cache_dir = cache_dir
        self.no_cache = no_cache
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, mode: str, text: str) -> Path:
        key_data = f"{self.settings.model_id}:{mode}:{PROMPT_VERSION}:{text}"
        key_hash = hashlib.sha256(key_data.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.json"

    def _load_cache(self, mode: str, text: str) -> Optional[ExtractionResult]:
        if self.no_cache:
            return None
        path = self._get_cache_path(mode, text)
        if path.exists():
            try:
                data = json.loads(path.read_text())
                record = InquiryRecord(**data["record"]) if data.get("record") else None
                return ExtractionResult(
                    record=record,
                    status=data["status"],
                    error=data.get("error"),
                    latency_s=data.get("latency_s", 0.0),
                    raw=data.get("raw")
                )
            except Exception:
                return None
        return None

    def _save_cache(self, mode: str, text: str, result: ExtractionResult):
        if self.no_cache:
            return
        path = self._get_cache_path(mode, text)
        data = asdict(result)
        if result.record:
            data["record"] = result.record.model_dump(mode="json")
        path.write_text(json.dumps(data))

    def extract(self, text: str, mode: str) -> ExtractionResult:
        if not text or not text.strip():
            return ExtractionResult(None, "empty_input")

        cached = self._load_cache(mode, text)
        if cached:
            return cached

        prompt = get_prompt(mode, text)
        config = GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json" if mode == "schema" else None,
        )

        retries = 0
        start_time = time.perf_counter()
        while retries <= self.settings.max_retries:
            try:
                response = self.client.models.generate_content(
                    model=self.settings.model_id,
                    contents=prompt,
                    config=config
                )
                latency = time.perf_counter() - start_time
                raw_text = response.text
                
                # Strip markdown fences if present
                cleaned_text = raw_text.strip()
                if cleaned_text.startswith("```json"):
                    cleaned_text = cleaned_text[7:]
                if cleaned_text.endswith("```"):
                    cleaned_text = cleaned_text[:-3]
                cleaned_text = cleaned_text.strip()

                try:
                    data = json.loads(cleaned_text)
                except json.JSONDecodeError:
                    return ExtractionResult(None, "bad_json", error="Invalid JSON", latency_s=latency, raw=raw_text)

                try:
                    record = InquiryRecord.model_validate(data)
                    result = ExtractionResult(record, "ok", latency_s=latency, raw=raw_text)
                    self._save_cache(mode, text, result)
                    return result
                except Exception as e:
                    return ExtractionResult(None, "schema_invalid", error=str(e), latency_s=latency, raw=raw_text)

            except Exception as e:
                # Basic 429/503 check - in a real SDK we'd check the status code
                err_str = str(e).lower()
                if "429" in err_str or "503" in err_str:
                    retries += 1
                    if retries <= self.settings.max_retries:
                        time.sleep(2 ** retries)
                        continue
                latency = time.perf_counter() - start_time
                return ExtractionResult(None, "provider_error", error=str(e), latency_s=latency)

        return ExtractionResult(None, "provider_error", error="Max retries exceeded")
