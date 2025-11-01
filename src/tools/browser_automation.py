"""Browser automation tool using Playwright."""

import asyncio
from typing import Dict, Any
from playwright.async_api import async_playwright
import time

async def _run_browser_operation(operation, *args, **kwargs):
    """Run a browser operation with a fresh browser instance."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        
        try:
            result = await operation(page, *args, **kwargs)
            return result
        finally:
            await browser.close()

async def _navigate_operation(page, url: str) -> Dict[str, Any]:
    """Navigate to a URL."""
    try:
        response = await page.goto(url, wait_until='networkidle', timeout=10000)
        title = await page.title()
        return {
            'success': True,
            'url': url,
            'title': title,
            'status': response.status if response else None
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'url': url
        }

async def _get_content_operation(page) -> Dict[str, Any]:
    """Get page content."""
    try:
        content = await page.content()
        title = await page.title()
        url = page.url
        return {
            'success': True,
            'title': title,
            'url': url,
            'content': content[:10000]  # Limit content size
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

async def _find_elements_operation(page, selector: str, attribute: str = None) -> Dict[str, Any]:
    """Find elements and extract text or attributes."""
    try:
        elements = await page.query_selector_all(selector)
        results = []
        
        for element in elements:
            if attribute:
                value = await element.get_attribute(attribute)
            else:
                value = await element.inner_text()
            results.append(value)
        
        return {
            'success': True,
            'selector': selector,
            'count': len(results),
            'results': results
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'selector': selector
        }

async def _click_element_operation(page, selector: str) -> Dict[str, Any]:
    """Click an element."""
    try:
        await page.click(selector)
        return {
            'success': True,
            'selector': selector,
            'action': 'clicked'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'selector': selector
        }

async def _fill_form_operation(page, selector: str, value: str) -> Dict[str, Any]:
    """Fill a form field."""
    try:
        await page.fill(selector, value)
        return {
            'success': True,
            'selector': selector,
            'value': value,
            'action': 'filled'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'selector': selector
        }

# Synchronous wrapper functions
def navigate_to(url: str) -> Dict[str, Any]:
    """Navigate to a URL."""
    return asyncio.run(_run_browser_operation(_navigate_operation, url))

def get_page_content() -> Dict[str, Any]:
    """Get page content."""
    return asyncio.run(_run_browser_operation(_get_content_operation))

def find_and_extract(selector: str, attribute: str = None) -> Dict[str, Any]:
    """Find and extract elements."""
    return asyncio.run(_run_browser_operation(_find_elements_operation, selector, attribute))

def click_element(selector: str) -> Dict[str, Any]:
    """Click an element."""
    return asyncio.run(_run_browser_operation(_click_element_operation, selector))

def fill_form(selector: str, value: str) -> Dict[str, Any]:
    """Fill a form field."""
    return asyncio.run(_run_browser_operation(_fill_form_operation, selector, value))

def cleanup_browser_sync():
    """Clean up browser (no-op for this implementation)."""
    pass  # No cleanup needed since we create fresh instances