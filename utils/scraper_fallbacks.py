"""Fallback scraping methods when primary methods fail."""

import requests
import re
from typing import Dict, Any, List

def simple_text_scraper(url: str, timeout: int = 15) -> Dict[str, Any]:
    """Ultra-simple scraper using only requests and regex."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, timeout=timeout, headers=headers)
        
        if response.status_code == 200:
            html = response.text
            
            # Extract title using regex
            title_match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else 'No title'
            
            # Extract text content (remove HTML tags)
            text_content = re.sub(r'<[^>]+>', ' ', html)
            text_content = re.sub(r'\s+', ' ', text_content).strip()
            
            return {
                'success': True,
                'title': title,
                'content': text_content[:1000],
                'method': 'simple_regex'
            }
        else:
            return {
                'success': False,
                'error': f'HTTP {response.status_code}',
                'method': 'simple_regex'
            }
            
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'method': 'simple_regex'
        }

def api_based_scraper(url: str) -> Dict[str, Any]:
    """Use web scraping APIs as fallback."""
    try:
        # Example using a hypothetical scraping API
        # You could integrate with services like ScrapingBee, Scrapfly, etc.
        
        # For now, return a placeholder
        return {
            'success': False,
            'error': 'API scraping not configured',
            'method': 'api_fallback'
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'method': 'api_fallback'
        }

def selenium_fallback(url: str) -> Dict[str, Any]:
    """Use Selenium as last resort for JavaScript-heavy sites."""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        # Setup Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        driver = webdriver.Chrome(options=chrome_options)
        driver.get(url)
        
        # Wait for page to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        
        title = driver.title
        content = driver.find_element(By.TAG_NAME, "body").text
        
        driver.quit()
        
        return {
            'success': True,
            'title': title,
            'content': content[:1000],
            'method': 'selenium'
        }
        
    except ImportError:
        return {
            'success': False,
            'error': 'Selenium not installed',
            'method': 'selenium'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'method': 'selenium'
        }

def smart_scraper_with_fallbacks(url: str) -> Dict[str, Any]:
    """Try multiple scraping methods in order of preference."""
    
    # Method 1: Try requests + BeautifulSoup (already in main code)
    # This is handled in the main scraping workflow
    
    # Method 2: Simple regex scraper
    result = simple_text_scraper(url)
    if result['success']:
        return result
    
    # Method 3: Selenium fallback
    result = selenium_fallback(url)
    if result['success']:
        return result
    
    # Method 4: API-based scraper
    result = api_based_scraper(url)
    if result['success']:
        return result
    
    # Final fallback
    return {
        'success': False,
        'error': 'All scraping methods failed',
        'title': 'Scraping Failed',
        'content': f'Could not extract content from {url}',
        'method': 'none'
    }

def get_scraping_recommendations(url: str) -> List[str]:
    """Provide recommendations when scraping fails."""
    recommendations = [
        "🔧 Install missing dependencies: pip install beautifulsoup4 lxml",
        "🌐 Try a different URL or check if the website is accessible",
        "⏰ The website might be temporarily down - try again later",
        "🛡️ The website might have anti-bot protection",
        "📱 Try accessing the mobile version of the site",
        "🔑 Some content might require authentication or cookies"
    ]
    
    # Add specific recommendations based on URL
    if 'cloudflare' in url.lower():
        recommendations.insert(0, "☁️ Cloudflare protection detected - consider using a proxy")
    
    if any(social in url.lower() for social in ['facebook', 'twitter', 'instagram']):
        recommendations.insert(0, "📱 Social media sites often require authentication")
    
    return recommendations