# 🎯 Company Enrichment System (Gemini AI Powered)

AI-powered company website analysis and business insight extraction system built for hackathons. **Now powered by Google Gemini AI.**

## Features

- **Smart Scraping**: Sitemap-first approach with fuzzy matching for relevant pages (About, Contact, Services)
- **Multi-Approach Fallback**: requests → homepage links → direct extraction
- **Token Optimization**: HTML stripping, boilerplate removal, content chunking
- **Anti-Hallucination AI**: Gemini 2.5 Flash with strict prompting to prevent fabricated data
- **Live Web App**: FastAPI backend + modern vanilla JS frontend
- **Loading States**: Visual feedback during enrichment (bonus feature)

## AI Provider: Google Gemini

- **Model**: `gemini-2.5-flash` (fast, cost-effective, 1M token context window)
- **API**: Free tier available at [Google AI Studio](https://aistudio.google.com/app/apikey)
- **Cost**: ~$0.00-0.01 per company (extremely cheap)
- **No JSON mode**: Uses strict prompt engineering + regex extraction for reliable structured output

## Project Structure

```
company-enricher/
├── app.py              # FastAPI backend (POST /enrich, GET /results)
├── scraper.py          # Smart multi-approach web scraper
├── ai_extractor.py     # Gemini-powered extraction with validation
├── frontend/
│   └── index.html      # Single-page UI with loading states
├── colab.ipynb         # Self-contained Colab notebook (Gemini version)
├── requirements.txt    # Python dependencies
└── .env.example        # Environment variables template
```

## Quick Start

### 1. Get Your Gemini API Key

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Click "Create API Key"
3. Copy the key (starts with `AIza...`)

### 2. Local Development

```bash
# Navigate to project
cd company-enricher

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set your Gemini API key
export GEMINI_API_KEY="AIza..."
# Windows: set GEMINI_API_KEY=AIza...

# Run the app
python app.py
```

The app will be available at `http://localhost:8000`

### 3. Google Colab

1. Open `colab.ipynb` in Google Colab
2. Add your `GEMINI_API_KEY` to Colab secrets (or paste when prompted)
3. Run all cells sequentially
4. When prompted, paste your JSON array of URLs
5. Receive perfectly formatted JSON output + `results.json` file

### 4. Deployment (Render - Free Tier)

1. Push code to GitHub
2. Create new Web Service on [Render](https://render.com)
3. Connect your GitHub repo
4. Set environment variable: `GEMINI_API_KEY`
5. Build command: `pip install -r requirements.txt`
6. Start command: `python app.py`
7. Deploy!

## API Endpoints

### POST /enrich
Enrich a single company website.

**Request:**
```json
{
  "website_name": "Example Tech Solutions",
  "url": "https://www.example-tech-solutions.com"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "website_name": "Example Tech Solutions",
    "company_name": "Example Tech Solutions Inc.",
    "address": "123 Innovation Drive, San Francisco, CA 94105",
    "mobile_number": "+1-555-019-8372",
    "mail": ["hello@example.com"],
    "core_service": "Enterprise Cloud Migration",
    "target_customer": "Mid-to-large manufacturing companies",
    "probable_pain_point": "Scaling legacy databases",
    "outreach_opener": "Hi team..."
  },
  "processing_time_ms": 12500
}
```

### GET /results
Retrieve all enriched companies.

### DELETE /results
Clear all stored results.

## Scraping Strategy

1. **Sitemap First**: Parses `sitemap.xml` to find all pages
2. **Fuzzy Matching**: Scores URLs for relevance (about, contact, services)
3. **Homepage Fallback**: Extracts internal links if no sitemap
4. **Content Cleaning**: Removes scripts, nav, footers, ads, cookie banners
5. **Token Optimization**: Truncates to ~15k chars (~3750 tokens)

## Anti-Hallucination Measures

- Temperature set to 0.1 (highly deterministic)
- Explicit instructions: "ONLY extract from provided text"
- JSON extraction via regex parsing (Gemini doesn't have native JSON mode)
- Email validation with regex
- Empty string defaults for missing fields
- No hardcoded data anywhere

## Evaluation Checklist

- [ ] Live app opens and shows UI
- [ ] "Show All Results" displays data correctly
- [ ] Enter unseen URL → Click Enrich → Returns valid JSON
- [ ] Colab notebook runs end-to-end with input prompt
- [ ] results.json is perfectly formatted
- [ ] No hardcoded or fake data
- [ ] Loading states visible during processing
- [ ] Graceful handling of missing fields (empty strings)

## Cost Optimization

- Uses `gemini-1.5-flash` (free tier: 15 requests/min, 1,500 requests/day)
- Token-optimized HTML cleaning reduces input by ~80%
- Average enrichment costs ~$0.00-0.01 per company (or free on tier)

## License

Built for hackathon use. MIT License.
