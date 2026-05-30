"""
Company Enrichment API - Gemini AI Powered
"""

import os
import json
import uuid
from typing import List, Dict, Optional

from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from scraper import SmartScraper
from ai_extractor import AIExtractor

load_dotenv()

app = FastAPI(
    title="Company Enrichment API",
    description="Gemini AI-powered company website analysis",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

enriched_companies: List[Dict] = []
scraper = SmartScraper(delay=0.5)

try:
    ai_extractor = AIExtractor()
    print("✅ Gemini AI Extractor initialized")
except ValueError as e:
    print(f"⚠️ {e}")
    ai_extractor = None

class EnrichRequest(BaseModel):
    website_name: str
    url: str

class EnrichResponse(BaseModel):
    success: bool
    data: Optional[Dict] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None

# FIX: Root route now serves the HTML UI instead of JSON
@app.get("/")
async def serve_frontend():
    if os.path.exists("frontend/index.html"):
        return FileResponse("frontend/index.html")
    return {"message": "Company Enrichment API", "endpoints": {"enrich": "POST /enrich", "results": "GET /results"}}

@app.post("/enrich", response_model=EnrichResponse)
async def enrich_company(request: EnrichRequest):
    start_time = datetime.now()
    
    if not ai_extractor:
        return EnrichResponse(success=False, error="Gemini API key not configured.", processing_time_ms=0)
    
    try:
        url = request.url
        if not url.startswith('http'):
            url = 'https://' + url
        website_name = request.website_name.strip()
        
        print(f"\n{'='*60}")
        print(f"🚀 ENRICHING: {website_name} | {url}")
        print(f"{'='*60}")
        
        scraped_data = scraper.scrape_company(url)
        
        if scraped_data['pages_scraped'] == 0:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            return EnrichResponse(success=False, error="Failed to scrape website.", processing_time_ms=processing_time)
        
        extracted = ai_extractor.extract(website_name, url, scraped_data)
        extracted['id'] = str(uuid.uuid4())
        extracted['url'] = url
        
        extracted['enriched_at'] = datetime.now(timezone.utc).isoformat()
        extracted['pages_scraped'] = scraped_data['pages_scraped']
        enriched_companies.append(extracted)
        
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        print(f"\n✅ Done: {extracted['company_name']} ({processing_time}ms)")
        
        return EnrichResponse(success=True, data=extracted, processing_time_ms=processing_time)
        
    except Exception as e:
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        return EnrichResponse(success=False, error=str(e), processing_time_ms=processing_time)

@app.get("/results")
async def get_results():
    return {"success": True, "count": len(enriched_companies), "data": enriched_companies}

@app.delete("/results")
async def clear_results():
    enriched_companies.clear()
    return {"success": True, "message": "All results cleared"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "ai_provider": "gemini", "timestamp": datetime.utcnow().isoformat()}

# Static files for any other assets (mounted AFTER API routes)
app.mount("/", StaticFiles(directory="frontend"), name="frontend")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)