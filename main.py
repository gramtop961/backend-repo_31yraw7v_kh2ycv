import os
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import db, create_document, get_documents
from schemas import Organization, Initiative, MetricDefinition, MetricEntry, ReportRequest, ReportSummary

app = FastAPI(title="ESG Reporting API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "ESG Reporting API running"}

@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": "❌ Not Set",
        "database_name": "❌ Not Set",
        "connection_status": "Not Connected",
        "collections": []
    }
    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
            response["database_name"] = db.name if hasattr(db, 'name') else "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                response["collections"] = db.list_collection_names()[0:20]
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️ Connected but Error: {str(e)[:80]}"
        else:
            response["database"] = "⚠️ Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:120]}"
    return response

# -------- Organizations --------
@app.post("/orgs")
def create_org(org: Organization):
    org_id = create_document("organization", org)
    return {"id": org_id}

@app.get("/orgs")
def list_orgs():
    return get_documents("organization")

# -------- Initiatives --------
@app.post("/initiatives")
def create_initiative(i: Initiative):
    # optional: validate org exists
    return {"id": create_document("initiative", i)}

@app.get("/initiatives")
def list_initiatives(org_id: Optional[str] = None):
    filt = {"org_id": org_id} if org_id else {}
    return get_documents("initiative", filt)

# -------- Metric Definitions --------
@app.post("/metrics/definitions")
def create_metric_def(md: MetricDefinition):
    return {"id": create_document("metricdefinition", md)}

@app.get("/metrics/definitions")
def list_metric_defs(org_id: Optional[str] = None):
    filt = {"org_id": org_id} if org_id else {}
    return get_documents("metricdefinition", filt)

# -------- Metric Entries --------
@app.post("/metrics/entries")
def create_metric_entry(me: MetricEntry):
    # If no unit/category given, try to inherit from definition
    if (me.unit is None) or (me.category is None):
        defs = db["metricdefinition"].find_one({"key": me.metric_key})
        if defs:
            if me.unit is None:
                me.unit = defs.get("unit")
            if me.category is None:
                me.category = defs.get("category")
    return {"id": create_document("metricentry", me)}

@app.get("/metrics/entries")
def list_metric_entries(org_id: Optional[str] = None, metric_key: Optional[str] = None, period: Optional[str] = None):
    filt = {}
    if org_id:
        filt["org_id"] = org_id
    if metric_key:
        filt["metric_key"] = metric_key
    if period:
        filt["period"] = period
    return get_documents("metricentry", filt)

# -------- Reports --------
@app.post("/reports/summary", response_model=ReportSummary)
def summary_report(req: ReportRequest):
    # Aggregate totals by category and emissions by scope
    filt = {"org_id": req.org_id}
    if req.period:
        filt["period"] = req.period

    entries = list(db["metricentry"].find(filt))

    totals_by_category = {"environment": 0.0, "social": 0.0, "governance": 0.0}
    emissions_by_scope = {"scope1": 0.0, "scope2": 0.0, "scope3": 0.0}

    for e in entries:
        cat = e.get("category")
        val = float(e.get("value", 0))
        if cat in totals_by_category:
            totals_by_category[cat] += val
        scope = e.get("scope")
        if scope in emissions_by_scope:
            emissions_by_scope[scope] += val

    # naive top initiatives: latest 5 for org
    initiatives = list(db["initiative"].find({"org_id": req.org_id}).limit(5))
    top_inits = [
        {"title": it.get("title"), "category": it.get("category"), "status": it.get("status")}
        for it in initiatives
    ]

    return ReportSummary(
        org_id=req.org_id,
        period=req.period,
        totals_by_category=totals_by_category,
        emissions_by_scope=emissions_by_scope,
        top_initiatives=top_inits,
    )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
