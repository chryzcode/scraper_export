#!/usr/bin/env python3
"""
Reliable Real Estate Scraper for Web App Integration
Handles automatic change detection and real-time updates
"""

import asyncio
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from crawler import crawl_marshall_website, get_references, normalize_reference
from optimized_crawler import crawl_marshall_website_optimized
from listing_classes import Property

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ScrapingResult:
    """Result of a scraping operation"""
    success: bool
    properties_found: int
    new_properties: int
    removed_properties: int
    updated_properties: int
    errors: List[str]
    duration: float
    timestamp: str

@dataclass
class PropertyChange:
    """Represents a change in property data"""
    type: str  # 'added', 'removed', 'updated'
    reference: str
    property_data: Optional[Dict] = None
    old_data: Optional[Dict] = None

class ReliableScraperService:
    """
    Reliable scraper service with automatic change detection
    Designed for web app integration with real-time updates
    """
    
    def __init__(self, data_file: str = "property_data.json", state_file: str = "scraper_state.json"):
        self.data_file = Path(data_file)
        self.state_file = Path(state_file)
        self.properties_cache: Dict[str, Dict] = {}
        self.last_scrape_time: Optional[datetime] = None
        self.is_running = False
        self.change_callbacks: List[Callable] = []
        
        # Load existing data
        self._load_properties_cache()
        
        # Headers for requests
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    def _load_properties_cache(self):
        """Load existing properties into cache"""
        try:
            if self.data_file.exists():
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    properties = json.load(f)
                    self.properties_cache = {
                        normalize_reference(prop.get('reference', '')): prop 
                        for prop in properties
                    }
                logger.info(f"Loaded {len(self.properties_cache)} properties into cache")
            else:
                logger.info("No existing data file found, starting fresh")
        except Exception as e:
            logger.error(f"Error loading properties cache: {e}")
            self.properties_cache = {}
    
    def _save_properties_cache(self):
        """Save properties cache to file"""
        try:
            properties_list = list(self.properties_cache.values())
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(properties_list, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(properties_list)} properties to {self.data_file}")
        except Exception as e:
            logger.error(f"Error saving properties cache: {e}")
    
    def add_change_callback(self, callback: Callable[[PropertyChange], None]):
        """Add callback for property changes"""
        self.change_callbacks.append(callback)
    
    def _notify_change(self, change: PropertyChange):
        """Notify all callbacks of a property change"""
        for callback in self.change_callbacks:
            try:
                callback(change)
            except Exception as e:
                logger.error(f"Error in change callback: {e}")
    
    def stop_scraping(self):
        """Stop the scraping process"""
        self.is_running = False
        print("Scraping stop signal sent")

    async def start_scraping(self, max_pages: Optional[int] = None) -> ScrapingResult:
        """
        Start scraping with automatic change detection
        Returns comprehensive result with change information
        """
        if self.is_running:
            raise RuntimeError("Scraper is already running")
        
        self.is_running = True
        start_time = time.time()
        errors = []
        
        try:
            logger.info("Starting reliable scraping with change detection")
            
            # Store previous state for comparison
            previous_properties = self.properties_cache.copy()
            previous_count = len(previous_properties)
            
            # Run the scraper
            await self._run_scraper(max_pages)
            
            # Analyze changes
            changes = self._analyze_changes(previous_properties)
            
            # Calculate results
            current_count = len(self.properties_cache)
            new_count = len([c for c in changes if c.type == 'added'])
            removed_count = len([c for c in changes if c.type == 'removed'])
            updated_count = len([c for c in changes if c.type == 'updated'])
            
            duration = time.time() - start_time
            self.last_scrape_time = datetime.now()
            
            result = ScrapingResult(
                success=True,
                properties_found=current_count,
                new_properties=new_count,
                removed_properties=removed_count,
                updated_properties=updated_count,
                errors=errors,
                duration=duration,
                timestamp=self.last_scrape_time.isoformat()
            )
            
            logger.info(f"Scraping completed: {new_count} new, {removed_count} removed, {updated_count} updated")
            return result
            
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            errors.append(str(e))
            return ScrapingResult(
                success=False,
                properties_found=len(self.properties_cache),
                new_properties=0,
                removed_properties=0,
                updated_properties=0,
                errors=errors,
                duration=time.time() - start_time,
                timestamp=datetime.now().isoformat()
            )
        finally:
            self.is_running = False
    
    async def _run_scraper(self, max_pages: Optional[int] = None):
        """Run the actual scraping process"""
        
        def progress_callback(progress, message, current_page, total_pages, properties_count):
            logger.info(f"📊 Progress: {progress}% - {message}")
        
        # Determine start page from state
        start_page = await self._get_resume_page()
        
        # Run optimized crawler
        crawl_marshall_website_optimized(
            url="https://marshallsspain.com/search-results/",
            headers=self.headers,
            start_page=start_page,
            end_page=max_pages,
            progress_callback=progress_callback,
            stop_signal=lambda: self.is_running,
            delay_range=(0.5, 1.5)  # Optimized delays
        )
        
        # Reload cache after scraping
        self._load_properties_cache()
    
    async def _get_resume_page(self) -> int:
        """Get the page to resume from based on state file"""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    last_page = state.get('lastProcessedPage', 0)
                    return max(1, last_page + 1)
        except Exception as e:
            logger.warning(f"Could not read state file: {e}")
        
        return 1
    
    def _analyze_changes(self, previous_properties: Dict[str, Dict]) -> List[PropertyChange]:
        """Analyze changes between previous and current properties"""
        changes = []
        current_properties = self.properties_cache
        
        # Find new properties
        for ref, prop in current_properties.items():
            if ref not in previous_properties:
                changes.append(PropertyChange(
                    type='added',
                    reference=prop.get('reference', ''),
                    property_data=prop
                ))
                self._notify_change(changes[-1])
        
        # Find removed properties
        for ref, prop in previous_properties.items():
            if ref not in current_properties:
                changes.append(PropertyChange(
                    type='removed',
                    reference=prop.get('reference', ''),
                    old_data=prop
                ))
                self._notify_change(changes[-1])
        
        # Find updated properties (simplified - just check if data changed)
        for ref, prop in current_properties.items():
            if ref in previous_properties:
                prev_prop = previous_properties[ref]
                if self._has_property_changed(prev_prop, prop):
                    changes.append(PropertyChange(
                        type='updated',
                        reference=prop.get('reference', ''),
                        property_data=prop,
                        old_data=prev_prop
                    ))
                    self._notify_change(changes[-1])
        
        return changes
    
    def _has_property_changed(self, old_prop: Dict, new_prop: Dict) -> bool:
        """Check if property data has changed"""
        # Compare key fields
        key_fields = ['price', 'description', 'image_urls', 'features']
        for field in key_fields:
            if old_prop.get(field) != new_prop.get(field):
                return True
        return False
    
    def get_all_properties_as_html(self) -> List[Dict]:
        """Get all properties with their HTML cards for web app display"""
        properties = []
        for prop in self.properties_cache.values():
            properties.append({
                'reference': prop.get('reference', ''),
                'price': prop.get('price', ''),
                'location': f"{prop.get('town', '')}, {prop.get('province', '')}".strip(', '),
                'type': prop.get('type', ''),
                'bedrooms': prop.get('bedrooms', ''),
                'bathrooms': prop.get('bathrooms', ''),
                'area': prop.get('build_area', ''),
                'images': prop.get('image_urls', []),
                'html_card': prop.get('html_card', ''),
                'url': prop.get('url', ''),
                'scraped_at': prop.get('scraped_at', ''),
                'features': prop.get('features', []),
                'amenities': prop.get('amenities', [])
            })
        
        return properties
    
    def get_property_by_reference(self, reference: str) -> Optional[Dict]:
        """Get a specific property by reference"""
        normalized_ref = normalize_reference(reference)
        return self.properties_cache.get(normalized_ref)
    
    def get_scraping_status(self) -> Dict:
        """Get current scraping status for web app"""
        return {
            'is_running': self.is_running,
            'total_properties': len(self.properties_cache),
            'last_scrape_time': self.last_scrape_time.isoformat() if self.last_scrape_time else None,
            'data_file_exists': self.data_file.exists(),
            'state_file_exists': self.state_file.exists()
        }
    
    async def start_monitoring(self, interval_minutes: int = 30):
        """
        Start automatic monitoring for changes
        Runs scraping at regular intervals
        """
        logger.info(f"Starting monitoring with {interval_minutes} minute intervals")
        
        while True:
            try:
                if not self.is_running:
                    logger.info("Running scheduled scrape check")
                    result = await self.start_scraping(max_pages=5)  # Check first 5 pages for changes
                    
                    if result.new_properties > 0 or result.removed_properties > 0:
                        logger.info(f"Changes detected: {result.new_properties} new, {result.removed_properties} removed")
                
                await asyncio.sleep(interval_minutes * 60)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

# Web App Integration Functions
def create_web_app_integration():
    """Create integration functions for web app"""
    
    scraper_service = ReliableScraperService()
    
    def on_property_change(change: PropertyChange):
        """Handle property changes for web app"""
        logger.info(f"🔄 Property {change.type}: {change.reference}")
        
        # This would typically send WebSocket updates to frontend
        # For now, just log the change
        if change.type == 'added':
            logger.info(f"➕ New property added: {change.reference}")
        elif change.type == 'removed':
            logger.info(f"➖ Property removed: {change.reference}")
        elif change.type == 'updated':
            logger.info(f"🔄 Property updated: {change.reference}")
    
    # Add change callback
    scraper_service.add_change_callback(on_property_change)
    
    return scraper_service

# Example usage for web app
async def main():
    """Example of how to use the reliable scraper service"""
    
    # Create scraper service
    scraper = create_web_app_integration()
    
    # Start scraping
    print("Starting reliable scraping...")
    result = await scraper.start_scraping(max_pages=10)
    
    print(f"Scraping completed:")
    print(f"   - Success: {result.success}")
    print(f"   - Properties found: {result.properties_found}")
    print(f"   - New properties: {result.new_properties}")
    print(f"   - Removed properties: {result.removed_properties}")
    print(f"   - Updated properties: {result.updated_properties}")
    print(f"   - Duration: {result.duration:.2f} seconds")
    
    # Get all properties for web app
    properties = scraper.get_all_properties_as_html()
    print(f"Ready to display {len(properties)} properties in web app")
    
    # Get status
    status = scraper.get_scraping_status()
    print(f"Status: {status}")

if __name__ == "__main__":
    asyncio.run(main())
