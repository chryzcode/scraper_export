#!/usr/bin/env python3
"""
Script to regenerate HTML cards for properties with proper image handling
"""

import json

def generate_html_card(prop_data):
    """Generate HTML card for a property"""
    try:
        # Build image section - check both 'images' and 'image_urls' fields
        image_html = ""
        if prop_data.get("images") and len(prop_data["images"]) > 0:
            image_html = f'<img src="{prop_data["images"][0]}" alt="Property Image" style="width:100%; height:200px; object-fit:cover; border-radius:8px 8px 0 0;">'
        elif prop_data.get("image_urls") and len(prop_data["image_urls"]) > 0:
            image_html = f'<img src="{prop_data["image_urls"][0]}" alt="Property Image" style="width:100%; height:200px; object-fit:cover; border-radius:8px 8px 0 0;">'
        else:
            image_html = '<div style="width:100%; height:200px; background:#f5f5f5; display:flex; align-items:center; justify-content:center; border-radius:8px 8px 0 0; color:#999;">No Image Available</div>'
        
        # Build property details
        title = prop_data.get("type", "Property") or "Property"
        location = f"{prop_data.get('town', '')}, {prop_data.get('province', '')}".strip(', ')
        price = prop_data.get("price", "Price on request")
        reference = prop_data.get("reference", "")
        bedrooms = prop_data.get("bedrooms", "")
        bathrooms = prop_data.get("bathrooms", "")
        area = prop_data.get("area", "") or prop_data.get("build_area", "")
        url = prop_data.get("url", "#")
        
        # Generate HTML card
        html_card = f'''<div style="border:1px solid #e5e5e5; border-radius:8px; overflow:hidden; box-shadow:0 2px 4px rgba(0,0,0,0.1); max-width:300px; font-family:Arial,sans-serif;">
                {image_html}
                <div style="padding:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:8px;">
                        <h3 style="margin:0; font-size:16px; font-weight:600; color:#1a1a1a;">{title}</h3>
                        <span style="background:#ff6b35; color:white; padding:2px 8px; border-radius:4px; font-size:12px; font-weight:500;">{reference}</span>
                    </div>
                    <p style="margin:0 0 8px 0; color:#666; font-size:14px;">{location}</p>
                    <div style="font-size:18px; font-weight:700; color:#ff6b35; margin-bottom:8px;">{price}</div>
                    <div style="color:#888; font-size:12px;">{bedrooms} bed • {bathrooms} bath • {area}</div>
                    <div style="margin-top:12px;">
                        <a href="{url}" target="_blank" style="background:#ff6b35; color:white; padding:8px 16px; text-decoration:none; border-radius:4px; font-size:14px; font-weight:500; display:inline-block;">View Details</a>
                    </div>
                </div>
            </div>'''
        
        return html_card
        
    except Exception as e:
        print(f"Error generating HTML card: {e}")
        return None

def regenerate_html_cards():
    """Regenerate HTML cards for all properties"""
    try:
        # Load existing properties
        with open('property_data.json', 'r', encoding='utf-8') as f:
            properties = json.load(f)
        
        print(f"Loaded {len(properties)} properties")
        
        # Regenerate HTML cards
        updated_count = 0
        for i, prop_data in enumerate(properties):
            new_html_card = generate_html_card(prop_data)
            if new_html_card:
                properties[i]['html_card'] = new_html_card
                updated_count += 1
            
            if (i + 1) % 100 == 0:
                print(f"Processed {i + 1} properties...")
        
        # Save updated properties
        with open('property_data.json', 'w', encoding='utf-8') as f:
            json.dump(properties, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Regenerated HTML cards for {updated_count} properties")
        
    except Exception as e:
        print(f"❌ Error regenerating HTML cards: {e}")

if __name__ == "__main__":
    regenerate_html_cards()