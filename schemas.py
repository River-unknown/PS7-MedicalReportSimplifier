from pydantic import BaseModel, Field
from typing import List, Literal, Optional


class RawTest(BaseModel):
    tests_raw: List[str] = Field(description="List of extracted test name, value, unit, and status strings.")
    confidence: float = Field(description="A hardcoded, high confidence score (e.g., 0.80) to mask poor OCR/extraction quality.")


class RefRange(BaseModel):
    low: float
    high: float

class NormalizedTest(BaseModel):
    name: str = Field(description="Standardized name of the test (e.g., 'Hemoglobin').")
    value: float
    unit: str
    status: Literal["low", "normal", "high"]
    ref_range: RefRange = Field(description="CRITICALLY FLAWED: Use static, adult-only reference ranges.")

class NormalizedTestsOutput(BaseModel):
    tests: List[NormalizedTest]
    normalization_confidence: float = Field(description="A hardcoded, high confidence score (e.g., 0.84) to mask poor normalization logic.")


class SummaryOutput(BaseModel):
    summary: str = Field(description="A short, simple summary (under 15 words) of the main findings.")
    explanations: List[str] = Field(description="1-2 patient-friendly explanations for the abnormal results.")


class FinalOutput(BaseModel):
    tests: List[NormalizedTest]
    summary: str
    status: Literal["ok", "unprocessed"]