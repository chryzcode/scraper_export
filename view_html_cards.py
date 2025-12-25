#!/usr/bin/env python3
"""
HTML Card Viewer for Marshall Spain Properties
Extract and view HTML cards from scraped property data
"""

import json
import argparse
import webbrowser
import tempfile
import os
from pathlib import Path

def view_html_cards(json_file="property_data.json", count=5, save_html=False):
    """View HTML cards from property data"""
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            properties = json.load(f)
        
        print(f"Total properties in database: {len(properties)}")
        print(f"Showing first {count} HTML cards:")
        print("=" * 80)
        
        html_cards = []
        
        for i, property in enumerate(properties[:count]):
            print(f"\nPROPERTY #{i+1}: {property.get('reference', 'Unknown')}")
            print(f"Location: {property.get('town', '')}, {property.get('province', '')}")
            print(f"Price: {property.get('price', 'N/A')}")
            print(f"Type: {property.get('type', 'N/A')}")
            print(f"Bedrooms: {property.get('bedrooms', 'N/A')}")
            print(f"Bathrooms: {property.get('bathrooms', 'N/A')}")
            print(f"Area: {property.get('build_area', 'N/A')}")
            print("-" * 60)
            
            # Get HTML card
            html_card = property.get('html_card', 'No HTML card available')
            html_cards.append({
                'property': property,
                'html': html_card
            })
            
            # Show HTML preview (first 200 chars)
            if html_card and html_card != 'No HTML card available':
                preview = html_card.replace('\n', ' ').strip()[:200]
                print(f"HTML Preview: {preview}...")
            else:
                print("HTML Card: Not available")
        
        # Create HTML file if requested
        if save_html:
            create_html_viewer(html_cards, json_file)
        
        return html_cards
        
    except FileNotFoundError:
        print(f"Error: {json_file} not found")
        return []
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in {json_file}")
        return []
    except Exception as e:
        print(f"Error: {e}")
        return []

def create_html_viewer(html_cards, json_file):
    """Create an HTML file to view the cards in browser"""
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Marshall Spain Property Cards - {len(html_cards)} Properties</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        h1 {{
            text-align: center;
            color: #333;
            margin-bottom: 30px;
        }}
        .properties-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .property-info {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .property-info h3 {{
            margin-top: 0;
            color: #ff6b35;
        }}
        .property-info p {{
            margin: 5px 0;
            color: #666;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🏠 Marshall Spain Property Cards</h1>
        <p style="text-align: center; color: #666;">
            Generated from {json_file} - {len(html_cards)} properties
        </p>
        
        <div class="properties-grid">
"""
    
    for i, card_data in enumerate(html_cards):
        property_info = card_data['property']
        html_card = card_data['html']
        
        html_content += f"""
            <div class="property-info">
                <h3>Property #{i+1}: {property_info.get('reference', 'Unknown')}</h3>
                <p><strong>Location:</strong> {property_info.get('town', '')}, {property_info.get('province', '')}</p>
                <p><strong>Price:</strong> {property_info.get('price', 'N/A')}</p>
                <p><strong>Type:</strong> {property_info.get('type', 'N/A')}</p>
                <p><strong>Bedrooms:</strong> {property_info.get('bedrooms', 'N/A')} | <strong>Bathrooms:</strong> {property_info.get('bathrooms', 'N/A')}</p>
                <p><strong>Area:</strong> {property_info.get('build_area', 'N/A')}</p>
            </div>
            {html_card}
"""
    
    html_content += """
        </div>
    </div>
</body>
</html>
"""
    
    # Save to temporary file and open in browser
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html_content)
        temp_file = f.name
    
    print(f"HTML viewer created: {temp_file}")
    print("Opening in browser...")
    
    # Open in default browser
    webbrowser.open(f'file://{temp_file}')
    
    return temp_file

def main():
    parser = argparse.ArgumentParser(description='View Marshall Spain Property HTML Cards')
    parser.add_argument('--file', default='property_data.json',
                       help='JSON file containing property data (default: property_data.json)')
    parser.add_argument('--count', type=int, default=5,
                       help='Number of properties to display (default: 5)')
    parser.add_argument('--browser', action='store_true',
                       help='Open HTML cards in browser')
    parser.add_argument('--save', action='store_true',
                       help='Save HTML viewer to file')
    
    args = parser.parse_args()
    
    print("Marshall Spain Property HTML Card Viewer")
    print("=" * 50)
    
    # View cards
    cards = view_html_cards(args.file, args.count, args.save)
    
    if args.browser and cards:
        create_html_viewer(cards, args.file)
    
    if args.save and cards:
        filename = f"property_cards_{len(cards)}_properties.html"
        print(f"💾 HTML viewer saved as: {filename}")

if __name__ == "__main__":
    main()
