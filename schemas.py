from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, Literal

class PromiseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    authority: str = ""
    description: str = ""
    target_value: Optional[float] = None
    target_unit: str = ""
    target_label: str = ""
    deadline: str = ""
    baseline_date: str = ""
    baseline_value: Optional[float] = None

class IndicatorCreate(BaseModel):
    name: str
    kind: Literal["activity", "output", "outcome", "impact"] = "output"
    unit: str = ""
    target_value: Optional[float] = None

class EvidenceCreate(BaseModel):
    promise_id: int
    indicator_id: Optional[int] = None
    url: HttpUrl
    publisher: str = "Unknown"
    source_type: str = "news"
    claim: str
    extracted_value: Optional[float] = None
    unit: str = ""
    publication_date: str = ""
    data_date: str = ""
    evidence_type: str = "reported"
    confidence_note: str = ""

class ReviewUpdate(BaseModel):
    status: Literal["verified", "rejected", "pending"]
    review_note: str = ""
