# 📁 File: agents/tools/web_scraper.py

import requests
from bs4 import BeautifulSoup
import time

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

SOURCES = [
    "https://www.cdc.gov/sepsis/hcp/clinical-care/index.html",
    "https://www.nice.org.uk/guidance/NG51",
    "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10773042/"
]

# Cache for storing scraped content
_content_cache = []
_cache_timestamp = 0
CACHE_DURATION = 3600  # 1 hour cache

def fetch_care_pathway_snippets():
    global _content_cache, _cache_timestamp
    
    # Return cached content if available and not expired
    current_time = time.time()
    if _content_cache and current_time - _cache_timestamp < CACHE_DURATION:
        return _content_cache
    
    # Try each source until we get successful content
    for url in SOURCES:
        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")
            
            # Extract main content - focus on paragraphs and lists
            content_parts = []
            
            # Get paragraphs
            paragraphs = soup.find_all("p")
            for p in paragraphs[:10]:  # First 10 paragraphs
                text = p.get_text(strip=True)
                if len(text) > 40 and any(keyword in text.lower() for keyword in ["sepsis", "antibiotic", "fluid", "monitor", "culture"]):
                    content_parts.append(text)
            
            # Get bullet points from lists
            lists = soup.find_all(["ul", "ol"])
            for lst in lists[:3]:  # First 3 lists
                items = lst.find_all("li")
                for item in items[:5]:  # First 5 items per list
                    text = item.get_text(strip=True)
                    if len(text) > 20:
                        content_parts.append(f"• {text}")
            
            if content_parts:
                # Take 3-5 most relevant lines
                selected_content = [
                    "• " + part for part in content_parts[:5]  # Just take first 5 and format as bullet points
                ]
                _content_cache = selected_content
                _cache_timestamp = current_time
                return selected_content
                
        except Exception as e:
            print(f"⚠️ Failed to scrape {url}: {e}")
            continue
    
    # Fallback to cached content or return standard sepsis care information
    if _content_cache:
        return _content_cache
    
    return ["Standard sepsis care pathway recommendations:",
            "• Administer broad-spectrum antibiotics within 1 hour of recognition",
            "• Obtain blood cultures before antibiotics if possible",
            "• Start fluid resuscitation with crystalloids (30mL/kg)",
            "• Monitor vital signs every 15-30 minutes",
            "• Measure lactate levels and consider vasopressors if MAP <65mmHg"]
