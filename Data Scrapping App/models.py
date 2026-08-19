from typing import Any, Optional
from pydantic import BaseModel, Field


class ScrapeRequest(BaseModel):
    api_key: str = Field(..., description="Your Serper API key")
    state: str = Field(..., description="US state name, e.g. 'Texas'")
    category: str = Field(..., description="Clinic category, e.g. 'Dental Clinics'")
    extract_emails: bool = Field(True, description="Whether to scrape emails from clinic websites")


class ClinicRecord(BaseModel):
    Name: str
    Address: str
    Phone: str
    Website: str
    Email: str
    City: str
    Rating: Any
    Reviews: Any


class ScrapeResponse(BaseModel):
    state: str
    category: str
    total: int
    records: list[dict]


class JobStatusResponse(BaseModel):
    job_id: str
    status: str                      # queued | running | done | error
    state: str
    category: str
    total: Optional[int] = None
    records: Optional[list[dict]] = None
    error: Optional[str] = None
