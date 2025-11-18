"""
Database Schemas for ESG Reporting

Each Pydantic model maps to a MongoDB collection (lowercased class name).
Use these models for validation in API endpoints.
"""
from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from datetime import date

# Core entities
class Organization(BaseModel):
    name: str = Field(..., description="Organization name")
    industry: Optional[str] = Field(None, description="Industry sector")
    headquarters: Optional[str] = Field(None, description="HQ location")
    employees: Optional[int] = Field(None, ge=0, description="Employee count")

class Initiative(BaseModel):
    org_id: str = Field(..., description="Organization id")
    title: str = Field(..., description="Initiative title")
    description: Optional[str] = Field(None, description="What this initiative does")
    category: Literal["environment","social","governance"] = Field("environment")
    status: Literal["planned","active","completed","on_hold"] = Field("planned")
    owner: Optional[str] = Field(None, description="Responsible person/team")

# Metric definitions
class MetricDefinition(BaseModel):
    org_id: Optional[str] = Field(None, description="If set, definition is scoped to an org; otherwise global")
    key: str = Field(..., description="Unique key, e.g., scope1_emissions, energy_kwh, water_kl, waste_kg, gender_diversity_pct")
    name: str = Field(..., description="Display name")
    unit: str = Field(..., description="Unit of measure (kgCO2e, kWh, %, etc.)")
    category: Literal["environment","social","governance"]
    notes: Optional[str] = None

# Metric entries (reported values)
class MetricEntry(BaseModel):
    org_id: str
    metric_key: str = Field(..., description="Key referencing a MetricDefinition")
    value: float = Field(..., description="Numeric value")
    unit: Optional[str] = Field(None, description="Override unit; defaults to definition")
    category: Optional[Literal["environment","social","governance"]] = None
    scope: Optional[Literal["scope1","scope2","scope3"]] = Field(None, description="For emissions metrics")
    period_type: Literal["month","quarter","year"] = "year"
    period: str = Field(..., description="e.g., 2024, 2024-Q1, 2024-01")
    as_of: Optional[date] = None
    notes: Optional[str] = None

# Report request/response models
class ReportRequest(BaseModel):
    org_id: str
    period_type: Literal["month","quarter","year"] = "year"
    period: Optional[str] = None

class ReportSummary(BaseModel):
    org_id: str
    period: Optional[str]
    totals_by_category: dict
    emissions_by_scope: dict
    top_initiatives: List[dict] = []

# Keep a minimal example for reference compatibility
class User(BaseModel):
    name: str
    email: str
    address: Optional[str] = None
    age: Optional[int] = None
    is_active: bool = True

class Product(BaseModel):
    title: str
    description: Optional[str] = None
    price: float
    category: str
    in_stock: bool = True
