#!/usr/bin/env python3
"""
IMOVA.AI - Property Images Backfill Script
Repairs the 315 properties that are missing images due to Marshall Spain DOM changes around page 84.
"""

import os
import sys
import json
import time
import random
import requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import psycopg2
from psycopg2.extras import RealDictCursor

# Database connection from environment
DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    print("❌ DATABASE_URL not found in environment variables")
    sys.exit(1)

class ImageBackfillProcessor:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
    def connect_db(self):
        """Connect to PostgreSQL database"""
        try:
            conn = psycopg2.connect(DATABASE_URL)
            return conn
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return None
    
    def get_properties_without_images(self):
        """Get all properties that have empty images arrays"""
        conn = self.connect_db()
        if not conn:
            return []
        
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                SELECT id, reference, title, external_url, source_url
                FROM properties 
                WHERE tenant_id = 22 
                AND (images IS NULL OR images::text = '[]')
                ORDER BY id DESC
                """
                cur.execute(query)
                properties = cur.fetchall()
                print(f"🔍 Found {len(properties)} properties without images")
                return properties
        except Exception as e:
            print(f"❌ Error fetching properties: {e}")
            return []
        finally:
            conn.close()
    
    def extract_images_from_property_page(self, url):
        """Extract images using the robust method from listing_classes.py"""
        try:
            # Add random delay to avoid rate limiting
            time.sleep(random.uniform(0.5, 2.0))
            
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            html_page = BeautifulSoup(response.content, "html.parser")
            image_urls = []
            
            # 🚀 ROBUST Gallery Images - Multiple selectors + lazy-loading support
            # Try multiple gallery selectors (Marshall Spain changed DOM structure)
            gallery_selectors = [
                "alpha-details-gallery",
                "gallery", 
                "owl-carousel",
                "property-details-gallery",
                "property-gallery",
                "photos"
            ]
            
            gallery_div = None
            for selector in gallery_selectors:
                gallery_div = html_page.find("div", class_=selector)
                if gallery_div:
                    print(f"✅ Found gallery with selector: {selector}")
                    break
            
            if gallery_div:
                # Extract from <img> tags (multiple attributes)
                for img in gallery_div.find_all("img"):
                    # Check multiple image attributes (lazy-loading support)
                    src = img.get('src') or img.get('data-src') or img.get('data-lazy') or img.get('data-original')
                    if not src and img.get('srcset'):
                        # Extract first URL from srcset
                        src = img.get('srcset').split(',')[0].split()[0]
                    
                    if src:
                        # Build absolute URL
                        if src.startswith('http'):
                            image_urls.append(src)
                        elif src.startswith('/') or src.startswith('uploads'):
                            full_url = urljoin(url, src)
                            image_urls.append(full_url)
                
                # Extract from <a> tags (lightbox galleries)
                for link in gallery_div.find_all("a", href=True):
                    href = link['href']
                    # Check if href looks like an image
                    if any(href.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                        if href.startswith('http'):
                            image_urls.append(href)
                        else:
                            full_url = urljoin(url, href)
                            image_urls.append(full_url)
                
                # Extract from <source> in <picture> tags
                for source in gallery_div.find_all("source"):
                    srcset = source.get('srcset')
                    if srcset:
                        src = srcset.split(',')[0].split()[0]
                        if src.startswith('http'):
                            image_urls.append(src)
                        else:
                            full_url = urljoin(url, src)
                            image_urls.append(full_url)
            
            # Fallback: Check for og:image if gallery is empty
            if not image_urls:
                og_image = html_page.find("meta", property="og:image")
                if og_image and og_image.get('content'):
                    image_urls.append(og_image.get('content'))
            
            # Remove duplicates and limit
            unique_images = list(dict.fromkeys(image_urls))
            return unique_images[:20]
            
        except Exception as e:
            print(f"❌ Error extracting images from {url}: {e}")
            return []
    
    def update_property_images(self, property_id, images):
        """Update the images field for a specific property"""
        conn = self.connect_db()
        if not conn:
            return False
        
        try:
            with conn.cursor() as cur:
                query = """
                UPDATE properties 
                SET images = %s, updated_at = NOW()
                WHERE id = %s AND tenant_id = 22
                """
                cur.execute(query, (json.dumps(images), property_id))
                conn.commit()
                return True
        except Exception as e:
            print(f"❌ Error updating property {property_id}: {e}")
            return False
        finally:
            conn.close()
    
    def run_backfill(self):
        """Main backfill process"""
        print("🚀 Starting IMOVA.AI Property Images Backfill...")
        
        # Get properties without images
        properties = self.get_properties_without_images()
        if not properties:
            print("✅ No properties need image backfill!")
            return
        
        success_count = 0
        error_count = 0
        
        for i, prop in enumerate(properties, 1):
            prop_id = prop['id']
            reference = prop['reference']
            title = prop['title']
            
            # Determine the URL to scrape
            url = prop['external_url'] or prop['source_url']
            if not url:
                print(f"⚠️  {i}/{len(properties)} - {reference}: No URL available")
                error_count += 1
                continue
            
            print(f"🔄 {i}/{len(properties)} - Processing {reference}: {title}")
            
            # Extract images
            images = self.extract_images_from_property_page(url)
            
            if images:
                # Update database
                if self.update_property_images(prop_id, images):
                    print(f"✅ {reference}: Updated with {len(images)} images")
                    success_count += 1
                else:
                    print(f"❌ {reference}: Failed to update database")
                    error_count += 1
            else:
                print(f"⚠️  {reference}: No images found")
                error_count += 1
            
            # Progress report every 25 properties
            if i % 25 == 0:
                print(f"📊 Progress: {i}/{len(properties)} processed, {success_count} successful, {error_count} errors")
        
        print(f"\n🎯 Backfill completed!")
        print(f"✅ Successfully updated: {success_count} properties")
        print(f"❌ Errors: {error_count} properties")
        print(f"📊 Total processed: {len(properties)} properties")

if __name__ == "__main__":
    processor = ImageBackfillProcessor()
    processor.run_backfill()