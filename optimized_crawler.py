#!/usr/bin/env python3
"""
Optimized Crawler for Marshall Spain Properties
Uses exact CSS selectors for faster, more efficient scraping
"""

import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.parse import urljoin
import json
from datetime import datetime

def get_page_html(url, headers=None):
    """Get HTML content of a page with optimized headers"""
    if headers is None:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.content, 'html.parser')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

def get_total_pages_optimized(html_page):
    """Get total pages using optimized selector"""
    try:
        # Look for pagination - more specific selector
        pagination = html_page.select('.pagination, .page-numbers, .pager')
        if pagination:
            # Find the last page number
            page_links = html_page.select('.pagination a, .page-numbers a, .pager a')
            if page_links:
                last_page = 1
                for link in page_links:
                    try:
                        page_num = int(link.get_text().strip())
                        if page_num > last_page:
                            last_page = page_num
                    except ValueError:
                        continue
                return last_page
        
        # Fallback: look for "Page X of Y" text
        page_text = html_page.find(string=lambda x: x and 'page' in x.lower() and 'of' in x.lower())
        if page_text:
            import re
            match = re.search(r'page\s+\d+\s+of\s+(\d+)', page_text.lower())
            if match:
                return int(match.group(1))
        
        return 1
    except Exception as e:
        print(f"Error getting total pages: {e}")
        return 1

def get_page_properties_optimized(html_page, base_url="https://marshallsspain.com"):
    """Get properties from a page using optimized selectors"""
    properties = []
    
    try:
        # Use the exact selector we identified
        property_items = html_page.select('.three-columns .columns')
        
        print(f"Found {len(property_items)} property containers")
        
        for item in property_items:
            try:
                # Get property link using optimized selector
                link_elem = item.select_one('a[href*="/property/"]')
                if not link_elem:
                    continue
                
                property_url = urljoin(base_url, link_elem.get('href'))
                
                # Get property image using optimized selector
                img_elem = item.select_one('img')
                image_url = img_elem.get('src') if img_elem else None
                
                # Get property price from text content
                price_text = None
                for text in item.find_all(string=True):
                    if '€' in text and any(char.isdigit() for char in text):
                        price_text = text.strip()
                        break
                
                # Get property title from link text or image alt
                title = None
                if link_elem.get_text().strip():
                    title = link_elem.get_text().strip()
                elif img_elem and img_elem.get('alt'):
                    title = img_elem.get('alt')
                
                # Get reference from URL or other elements
                reference = None
                if '/property/' in property_url:
                    ref_part = property_url.split('/property/')[-1].split('_')[0]
                    if ref_part.isdigit():
                        reference = ref_part
                
                # Create property data
                property_data = {
                    'url': property_url,
                    'reference': reference,
                    'title': title,
                    'price': price_text,
                    'image_url': image_url,
                    'scraped_at': datetime.now().isoformat()
                }
                
                properties.append(property_data)
                
            except Exception as e:
                print(f"Error processing property item: {e}")
                continue
        
        print(f"Successfully extracted {len(properties)} properties")
        return properties
        
    except Exception as e:
        print(f"Error getting page properties: {e}")
        return []

def crawl_marshall_website_optimized(url="https://marshallsspain.com/search-results/", 
                                   headers=None, 
                                   start_page=1, 
                                   end_page=None, 
                                   progress_callback=None, 
                                   stop_signal=None,
                                   delay_range=(0.5, 1.5)):
    """
    Optimized crawler with exact selectors and reduced delays
    """
    print(f"🚀 Starting OPTIMIZED crawl from page {start_page}")
    
    # Get first page to determine total pages
    first_page_url = f"{url}page/{start_page}/" if start_page > 1 else url
    html_page = get_page_html(first_page_url, headers)
    
    if not html_page:
        print("❌ Failed to get first page")
        return
    
    # Get total pages
    total_pages = get_total_pages_optimized(html_page)
    if end_page is None:
        end_page = total_pages
    
    print(f"📊 Total pages to scrape: {total_pages}")
    print(f"🎯 Scraping pages {start_page} to {end_page}")
    
    all_properties = []
    successful_pages = 0
    
    for page in range(start_page, end_page + 1):
        # Check for stop signal
        if stop_signal and not stop_signal():
            print("🛑 Scraping stopped by user request")
            break
        
        try:
            page_url = f"{url}page/{page}/" if page > 1 else url
            
            print(f"📄 Scraping page {page}/{end_page}...")
            
            html_page = get_page_html(page_url, headers)
            if not html_page:
                print(f"❌ Failed to get page {page}")
                continue
            
            # Get properties using optimized method
            page_properties = get_page_properties_optimized(html_page)
            
            if page_properties:
                all_properties.extend(page_properties)
                successful_pages += 1
                print(f"✅ Page {page}: {len(page_properties)} properties")
            else:
                print(f"⚠️ Page {page}: No properties found")
            
            # Call progress callback
            if progress_callback:
                progress_callback(page, end_page, len(page_properties))
            
            # Optimized delay - much shorter
            if page < end_page:  # Don't delay after last page
                delay = random.uniform(*delay_range)
                time.sleep(delay)
            
        except Exception as e:
            print(f"❌ Error on page {page}: {e}")
            continue
    
    print(f"🎉 OPTIMIZED scraping completed!")
    print(f"📊 Successfully scraped {successful_pages}/{end_page - start_page + 1} pages")
    print(f"🏠 Total properties found: {len(all_properties)}")
    
    return all_properties

def save_properties_optimized(properties, filename="optimized_property_data.json"):
    """Save properties to JSON file"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(properties, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved {len(properties)} properties to {filename}")
    except Exception as e:
        print(f"❌ Error saving properties: {e}")

if __name__ == "__main__":
    # Test the optimized crawler
    print("🧪 Testing optimized crawler...")
    
    # Test with just 2 pages to verify it works
    properties = crawl_marshall_website_optimized(
        start_page=1,
        end_page=2,
        delay_range=(0.3, 0.8)  # Even faster for testing
    )
    
    if properties:
        save_properties_optimized(properties)
        print(f"✅ Test completed successfully!")
        print(f"📊 Found {len(properties)} properties in test run")
    else:
        print("❌ Test failed - no properties found")
