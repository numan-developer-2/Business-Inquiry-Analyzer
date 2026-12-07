"""Validated shape of one client inquiry.

Null policy
-----------
Every field except ``summary`` is optional. When the source message does not
state that fact, the value is JSON null (Python None). Callers must not guess
a fill-in value. ``summary`` is always required: it is a short restatement of
the message, not a fact pulled from a missing field.

Budget ranges become null
-------------------------
If the client gives a range ("50-80k", "between 2 and 3 lakh") rather than one
amount, the extracted ``budget`` is null. A range is not a single price, and
picking the low end, the high end, or the midpoint would invent a number.
This model accepts only a single number >= 0, or null. Shorthand such as
"50k" is resolved by the extractor before validation; this model does not
interpret "k" or "lakh".

``needs_review`` is not a field. Review flags are computed later in Python
from the validated record and the source text.

The extractor validates the raw response text with this model. It does not
use ``response.parsed``. In google-genai 3.7.0 that attribute is filled by
``model_validate_json``, and a validation or JSON error is swallowed, so a
bad payload would look like a missing parse instead of a classified failure.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Active ISO 4217 alphabetic codes. Embedded so validation does not call the
# network. The dataset uses PKR, USD, GBP, EUR, and AED; the rest are accepted
# so a real code is not rejected just because this week's samples skip it.
ISO_4217_CODES = frozenset(
    {
        "AED", "AFN", "ALL", "AMD", "AOA", "ARS", "AUD", "AWG", "AZN",
        "BAM", "BBD", "BDT", "BGN", "BHD", "BIF", "BMD", "BND", "BOB",
        "BOV", "BRL", "BSD", "BTN", "BWP", "BYN", "BZD", "CAD", "CDF",
        "CHE", "CHF", "CHW", "CLF", "CLP", "CNY", "COP", "COU", "CRC",
        "CUP", "CVE", "CZK", "DJF", "DKK", "DOP", "DZD", "EGP", "ERN",
        "ETB", "EUR", "FJD", "FKP", "GBP", "GEL", "GHS", "GIP", "GMD",
        "GNF", "GTQ", "GYD", "HKD", "HNL", "HTG", "HUF", "IDR", "ILS",
        "INR", "IQD", "IRR", "ISK", "JMD", "JOD", "JPY", "KES", "KGS",
        "KHR", "KMF", "KPW", "KRW", "KWD", "KYD", "KZT", "LAK", "LBP",
        "LKR", "LRD", "LSL", "LYD", "MAD", "MDL", "MGA", "MKD", "MMK",
        "MNT", "MOP", "MRU", "MUR", "MVR", "MWK", "MXN", "MXV", "MYR",
        "MZN", "NAD", "NGN", "NIO", "NOK", "NPR", "NZD", "OMR", "PAB",
        "PEN", "PGK", "PHP", "PKR", "PLN", "PYG", "QAR", "RON", "RSD",
        "RUB", "RWF", "SAR", "SBD", "SCR", "SDG", "SEK", "SGD", "SHP",
        "SLE", "SOS", "SRD", "SSP", "STN", "SVC", "SYP", "SZL", "THB",
        "TJS", "TMT", "TND", "TOP", "TRY", "TTD", "TWD", "TZS", "UAH",
        "UGX", "USD", "USN", "UYI", "UYU", "UYW", "UZS", "VED", "VES",
        "VND", "VUV", "WST", "XAF", "XCD", "XOF", "XPF", "YER", "ZAR",
        "ZMW", "ZWG",
    }
)

# A single non-negative decimal. Commas, "k", "lakh", and ranges are rejected.
_PLAIN_BUDGET = re.compile(r"^\d+(\.\d+)?$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Service(str, Enum):
    """Allowed service lines. Anything outside this list is invalid, not 'other'."""

    web_development = "web_development"
    mobile_app = "mobile_app"
    ai_ml_solution = "ai_ml_solution"
    ui_ux_design = "ui_ux_design"
    maintenance_support = "maintenance_support"
    other = "other"


class InquiryRecord(BaseModel):
    """One validated inquiry. Absent facts are null; summary is required."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    service: Optional[Service] = Field(
        default=None,
        description="Service line, or null when the message does not make it clear.",
    )
    project_type: Optional[str] = Field(
        default=None,
        description="Short free-text description of the work, or null if not stated.",
    )
    budget: Optional[float] = Field(
        default=None,
        ge=0,
        description=(
            "Single budget amount, or null. A stated range is null, not a guess. "
            "Must be >= 0 when present."
        ),
    )
    currency: Optional[str] = Field(
        default=None,
        description="ISO 4217 alphabetic code, uppercased, or null if not stated.",
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Deadline as an ISO date (YYYY-MM-DD), or null if not stated.",
    )
    summary: str = Field(
        min_length=5,
        max_length=300,
        description="5 to 300 character restatement of the inquiry.",
    )

    @field_validator("service", mode="before")
    @classmethod
    def blank_service_is_null(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("project_type", mode="before")
    @classmethod
    def blank_project_type_is_null(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, str):
            text = value.strip()
            return text or None
        raise ValueError("project_type must be text or null")

    @field_validator("budget", mode="before")
    @classmethod
    def budget_is_number_or_null(cls, value: object) -> object:
        """Accept a single number or null. Do not interpret ranges or shorthand."""
        if value is None:
            return None
        # bool is a subclass of int; a boolean is not a budget.
        if isinstance(value, bool):
            raise ValueError("budget must be a number >= 0 or null")
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            text = value.strip()
            if text == "":
                return None
            if _PLAIN_BUDGET.fullmatch(text):
                return float(text)
            raise ValueError(
                "budget must be a single number or null; "
                "ranges and shorthand are not stored as a budget"
            )
        raise ValueError("budget must be a number >= 0 or null")

    @field_validator("currency", mode="before")
    @classmethod
    def currency_is_iso_or_null(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("currency must be an ISO 4217 code or null")
        code = value.strip().upper()
        if code == "":
            return None
        if code not in ISO_4217_CODES:
            raise ValueError("currency must be an ISO 4217 alphabetic code or null")
        return code

    @field_validator("deadline", mode="before")
    @classmethod
    def deadline_is_iso_date_or_null(cls, value: object) -> object:
        if value is None:
            return None
        # datetime is a subclass of date. A timestamp is not an ISO date.
        if isinstance(value, datetime):
            raise ValueError("deadline must be an ISO date YYYY-MM-DD or null")
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            text = value.strip()
            if text == "":
                return None
            if not _ISO_DATE.fullmatch(text):
                raise ValueError("deadline must be an ISO date YYYY-MM-DD or null")
            # fromisoformat also rejects impossible dates such as 2026-02-31.
            return date.fromisoformat(text)
        raise ValueError("deadline must be an ISO date YYYY-MM-DD or null")
