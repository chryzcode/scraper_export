#!/usr/bin/env python3
"""
Marshall Spain Property Scraper - Main Entry Point
Smart resume functionality with real-time streaming
"""

import argparse
import sys
import os
from crawler import crawl_marshall_website

def main():
    parser = argparse.ArgumentParser(description='Marshall Spain Property Scraper')
    parser.add_argument('--start-page', type=int, default=1, 
                       help='Page number to start scraping from (default: 1)')
    parser.add_argument('--end-page', type=int, default=None,
                       help='Page number to end scraping at (default: all pages)')
    parser.add_argument('--url', type=str, 
                       default='https://marshallsspain.com/search-results/',
                       help='Base URL to scrape from')
    
    args = parser.parse_args()
    
    # Headers to mimic a real browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    print(f"Starting Marshall Spain scraper...")
    print(f"Start page: {args.start_page}")
    print(f"End page: {args.end_page or 'all pages'}")
    print(f"URL: {args.url}")
    print("-" * 50)
    
    try:
        # Progress callback for real-time updates
        def progress_callback(progress, message, current_page, total_pages, properties_count):
            progress_data = {
                "progress": progress,
                "message": message,
                "currentPage": current_page,
                "totalPages": total_pages,
                "propertiesProcessed": properties_count
            }
            print(f"PROGRESS: {progress_data}")
        
        # Start the crawling process
        crawl_marshall_website(
            url=args.url,
            headers=headers,
            start_page=args.start_page,
            end_page=args.end_page,
            progress_callback=progress_callback
        )
        
        print("Scraping completed successfully!")
        
    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error during scraping: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
