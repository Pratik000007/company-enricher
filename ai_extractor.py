"""
AI Extractor Module - Google Gemini AI
"""

import os
import json
import re
from typing import Dict, List, Optional
import google.generativeai as genai

class AIExtractor:
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.5-flash"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found.")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(
            model_name=model,
            safety_settings=[
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
            ]
        )

    def _build_extraction_prompt(self, website_name: str, text_content: str) -> str:
        prompt = f"""You are a precise business intelligence extractor...

WEBSITE NAME: {website_name}
TEXT CONTENT:
{text_content}

Return ONLY JSON: {{"company_name": "...", "address": "", "mobile_number": "", "mail": [], "core_service": "", "target_customer": "", "probable_pain_point": "", "outreach_opener": ""}}

OUTPUT ONLY JSON. NO MARKDOWN."""
        return prompt

    def _extract_json_from_text(self, text: str) -> Optional[Dict]:
        if not text or not text.strip():
            return None
        
        text = text.strip()
        
        # Strategy 1: Find JSON between first { and last }
        # Strategy 1: Direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Strategy 2: Regex extraction (Catches JSON even if AI adds conversational text before/after)
        try:
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
        
        return None

    def extract(self, website_name: str, website_url: str, scraped_data: Dict) -> Dict:
        """
        Extract business insights from scraped content using Gemini
        Returns dict matching the required JSON schema
        """
        text_content = scraped_data.get('combined_text', '')

        if not text_content or len(text_content.strip()) < 50:
            return self._minimal_extraction(website_name, website_url)

        prompt = self._build_extraction_prompt(website_name, text_content)

        try:
            response = self.model.generate_content(
                prompt,
                # We remove response_mime_type to prevent the API from truncating early
                # We increase max_output_tokens to guarantee it finishes the JSON
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,  
                    max_output_tokens=8192, 
                )
            )

            raw_output = response.text
            extracted = self._extract_json_from_text(raw_output)

            if not extracted:
                print(f"   ⚠️ Could not parse JSON. AI Output:\n{raw_output}")
                return self._minimal_extraction(website_name, website_url)

            return self._validate_and_clean(extracted, website_name, website_url)

        except Exception as e:
            print(f"   ⚠️ Gemini extraction exception: {e}")
            return self._minimal_extraction(website_name, website_url)

    def _validate_and_clean(self, data: Dict, website_name: str, website_url: str) -> Dict:
        """Ensure output matches required schema exactly"""
        return {
            "website_name": website_name,
            "company_name": data.get("company_name", website_name) or website_name,
            "address": self._clean_field(data.get("address", "")),
            "mobile_number": self._clean_field(data.get("mobile_number", "")),
            "mail": self._clean_email_list(data.get("mail", [])),
            "core_service": self._clean_field(data.get("core_service", "")),
            "target_customer": self._clean_field(data.get("target_customer", "")),
            "probable_pain_point": self._clean_field(data.get("probable_pain_point", "")),
            "outreach_opener": self._clean_field(data.get("outreach_opener", ""))
        }

    def _clean_field(self, value) -> str:
        if value is None:
            return ""
        if isinstance(value, list):
            return ", ".join(str(v) for v in value)
        return str(value).strip()

    def _clean_email_list(self, emails) -> List[str]:
        if not emails:
            return []
        if isinstance(emails, str):
            emails = [emails]

        valid_emails = []
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        for email in emails:
            email = str(email).strip()
            if email_pattern.match(email):
                valid_emails.append(email)
        return valid_emails

    def _minimal_extraction(self, website_name: str, website_url: str) -> Dict:
        return {
            "website_name": website_name,
            "company_name": website_name,
            "address": "N/A",
            "mobile_number": "N/A",
            "mail": [],
            "core_service": "Data unavailable",
            "target_customer": "Data unavailable",
            "probable_pain_point": "Data unavailable",
            "outreach_opener": f"Hi team, I noticed {website_name} and would love to connect."
        }