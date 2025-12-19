"""GPU-accelerated browser automation for faster content extraction."""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time

class GPUBrowserAutomation:
    """Browser automation with GPU acceleration."""
    
    def __init__(self):
        self.driver = None
        
    def setup_gpu_browser(self):
        """Setup Chrome with GPU acceleration."""
        chrome_options = Options()
        
        # GPU acceleration options
        chrome_options.add_argument('--enable-gpu')
        chrome_options.add_argument('--use-gl=desktop')
        chrome_options.add_argument('--enable-webgl')
        chrome_options.add_argument('--ignore-gpu-blacklist')
        chrome_options.add_argument('--disable-gpu-sandbox')
        
        # Performance options
        chrome_options.add_argument('--max_old_space_size=4096')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--no-sandbox')
        
        # For headless with GPU
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--disable-software-rasterizer')
        
        self.driver = webdriver.Chrome(options=chrome_options)
        return self.driver
    
    def extract_with_gpu_acceleration(self, url: str) -> dict:
        """Extract content using GPU-accelerated rendering."""
        if not self.driver:
            self.setup_gpu_browser()
            
        try:
            self.driver.get(url)
            
            # Wait for GPU-accelerated rendering
            time.sleep(2)
            
            # Extract content
            title = self.driver.title
            content = self.driver.find_element(By.TAG_NAME, "body").text
            
            return {
                "title": title,
                "content": content,
                "url": url,
                "extraction_method": "gpu_accelerated"
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "extraction_method": "gpu_accelerated_failed"
            }
    
    def cleanup(self):
        """Clean up browser resources."""
        if self.driver:
            self.driver.quit()