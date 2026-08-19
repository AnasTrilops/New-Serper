import re
import threading
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
import pandas as pd
import io
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from models import ScrapeRequest, ScrapeResponse, JobStatusResponse
from scraper import run_scraper
from state_data import state_to_cities
from query_presets import query_presets
from job_store import job_store

app = FastAPI(
    title="Clinic Scraper API",
    description="Healthcare lead scraper — collects clinic names, websites, phones, ratings and emails.",
    version="1.0.0",
)

# ──────────────────────────────────────────────
# INFO ENDPOINTS
# ──────────────────────────────────────────────

@app.get("/states", summary="List all supported US states")
def list_states():
    return {"states": sorted(state_to_cities.keys())}


@app.get("/states/{state}/cities", summary="List cities for a given state")
def list_cities(state: str):
    cities = state_to_cities.get(state)
    if cities is None:
        raise HTTPException(status_code=404, detail=f"State '{state}' not found.")
    return {"state": state, "cities": cities, "count": len(cities)}


@app.get("/categories", summary="List all search categories")
def list_categories():
    return {"categories": list(query_presets.keys())}


# ──────────────────────────────────────────────
# SCRAPE ENDPOINTS
# ──────────────────────────────────────────────

@app.post("/scrape", response_model=ScrapeResponse, summary="Scrape clinics synchronously")
def scrape(request: ScrapeRequest):
    """
    Scrape clinic leads for a given state and category.

    Returns a list of records with name, address, phone, website, email,
    city, rating, and review count.
    """
    cities = state_to_cities.get(request.state)
    if not cities:
        raise HTTPException(status_code=400, detail=f"State '{request.state}' not found.")

    query = query_presets.get(request.category)
    if not query:
        raise HTTPException(status_code=400, detail=f"Category '{request.category}' not found.")

    df = run_scraper(
        api_key=request.api_key,
        query=query,
        cities=cities,
        extract_emails=request.extract_emails,
    )

    records = df.to_dict(orient="records")
    return ScrapeResponse(
        state=request.state,
        category=request.category,
        total=len(records),
        records=records,
    )


@app.post("/scrape/download", summary="Scrape and download as Excel file")
def scrape_download(request: ScrapeRequest):
    """
    Same as /scrape but returns the results as a downloadable .xlsx file.
    """
    cities = state_to_cities.get(request.state)
    if not cities:
        raise HTTPException(status_code=400, detail=f"State '{request.state}' not found.")

    query = query_presets.get(request.category)
    if not query:
        raise HTTPException(status_code=400, detail=f"Category '{request.category}' not found.")

    df = run_scraper(
        api_key=request.api_key,
        query=query,
        cities=cities,
        extract_emails=request.extract_emails,
    )

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Clinics")
    buffer.seek(0)

    state_slug = re.sub(r"[^a-z0-9]+", "_", request.state.lower()).strip("_")
    cat_slug = re.sub(r"[^a-z0-9]+", "_", request.category.lower()).strip("_")
    filename = f"{state_slug}_{cat_slug}_clinics.xlsx"

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ──────────────────────────────────────────────
# ASYNC / BACKGROUND JOB ENDPOINTS
# ──────────────────────────────────────────────

@app.post("/scrape/async", summary="Start a background scrape job")
def scrape_async(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """
    Kicks off a scrape job in the background and returns a job_id immediately.
    Poll GET /jobs/{job_id} for status and results.
    """
    cities = state_to_cities.get(request.state)
    if not cities:
        raise HTTPException(status_code=400, detail=f"State '{request.state}' not found.")

    query = query_presets.get(request.category)
    if not query:
        raise HTTPException(status_code=400, detail=f"Category '{request.category}' not found.")

    job_id = job_store.create_job(request.state, request.category)

    background_tasks.add_task(
        _run_background_scrape,
        job_id=job_id,
        api_key=request.api_key,
        query=query,
        cities=cities,
        extract_emails=request.extract_emails,
    )

    return {"job_id": job_id, "status": "queued", "message": "Scrape job started."}


def _run_background_scrape(job_id, api_key, query, cities, extract_emails):
    job_store.set_running(job_id)
    try:
        df = run_scraper(
            api_key=api_key,
            query=query,
            cities=cities,
            extract_emails=extract_emails,
        )
        job_store.set_done(job_id, df)
    except Exception as exc:
        job_store.set_error(job_id, str(exc))


@app.get("/jobs/{job_id}", response_model=JobStatusResponse, summary="Check background job status")
def get_job(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return job


@app.get("/jobs/{job_id}/download", summary="Download completed job results as Excel")
def download_job(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    if job["status"] != "done":
        raise HTTPException(status_code=409, detail=f"Job is not done yet (status: {job['status']}).")

    df = pd.DataFrame(job["records"])
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Clinics")
    buffer.seek(0)

    filename = f"{job['state']}_{job['category']}_clinics.xlsx".replace(" ", "_").lower()
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@app.delete("/jobs/{job_id}", summary="Delete a background job")
def delete_job(job_id: str):
    removed = job_store.delete(job_id)
    if not removed:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return {"message": f"Job '{job_id}' deleted."}
