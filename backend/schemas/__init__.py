"""Pydantic schemas — single source of truth for the API contract."""
from __future__ import annotations

from pydantic import BaseModel, Field


class CheckRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Pasted message/SMS/link text")
    url: str | None = Field(None, description="Optional separately-supplied URL")
    lang: str = Field("ms", pattern="^(ms|en)$")


class FindingOut(BaseModel):
    rule: str
    weight: int
    snippet: str
    offset: int
    detail: str = ""


class CategoryOut(BaseModel):
    name: str
    label: str
    score: int
    findings: list[FindingOut]


class NarrativeOut(BaseModel):
    text: str
    source: str  # "llm" | "fallback"
    model: str = ""


class CheckResponse(BaseModel):
    overall_score: int
    level: str
    label_ms: str
    label_en: str
    icon: str
    categories: list[CategoryOut]
    recommendations: list[str]
    narrative: NarrativeOut
    reasons: list[dict]  # top-3 plain reasons for Simple mode
    links_table: list[dict]  # defanged links found in the message
    ai: dict | None = None   # AI second opinion (runs when the server has a key)
    reputation: dict | None = None  # Spamhaus DBL result for link hostnames
    meta: dict


class LogsRequest(BaseModel):
    log_text: str = Field(..., min_length=1)
    lang: str = Field("en", pattern="^(ms|en)$")


class ParseReportOut(BaseModel):
    format: str
    total_lines: int
    parsed: int
    skipped: int
    detected_columns: list[str]


class IncidentEventOut(BaseModel):
    ts: str | None
    user: str
    action: str
    ip: str
    status: str
    resource: str
    raw: str
    line: int


class IncidentOut(BaseModel):
    id: str
    actor: str
    start: str | None
    end: str | None
    users: list[str]
    ips: list[str]
    severity: int
    types: list[str]
    summary: str
    events: list[IncidentEventOut]
    findings: list[dict]


class LogsResponse(BaseModel):
    anomalies: list[dict]
    incidents: list[IncidentOut]
    stats: dict
    narrative: NarrativeOut
    parse_report: ParseReportOut
    meta: dict


class HealthResponse(BaseModel):
    status: str
    version: str
    llm_enabled: bool
