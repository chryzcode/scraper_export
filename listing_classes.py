import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime

class Property:

    def __init__(self, url, headers):
        try:
            response = requests.get(url, headers = headers)
            response.raise_for_status()
            self.html_page = BeautifulSoup(response.content, "html.parser")

        except requests.RequestException as e:
            print(f"Error fetching the URL: {e}")
            return None
        
        except Exception as e:
            print(f"Error parsing the page: {e}")
            return None

        self.apartments_data = {
            "url": url,
            "price": None,
            "reference": None,
            "country": None,
            "province": None,
            "town": None,
            "type": None,
            "property_view": None,
            "situation": None,
            "pool": None,
            "parking": None,
            "build_area": None,
            "plot_area": None,
            "bedrooms": None,
            "bathrooms": None,
            "fees_ibi": None,
            "description": None,
            "image_urls": [],
            "features": [],
            "amenities": [],
            "scraped_at": datetime.now().isoformat(),
            "html_card": None
        }


    def pull_data(self):

        # Extract price

        try: 
            price_element = self.html_page.find("h1") or self.html_page.find(
                "span", class_="price"
            )
            if price_element:
                price_text = price_element.get_text(strip=True)
                self.apartments_data["price"] = price_text
        except:
            print("Error parsing price")

        try:
            details_section = self.html_page.find("div", class_="alpha-details one-column mts mb")
        except Exception as e:
            print(f"Error parsing details section: {e}")
            details_section = None
        
        # Only proceed if details_section was found
        if details_section:
            try:
                # extract reference
                reference_element = details_section.find("span", class_="reference")
                if reference_element:
                    reference_text = reference_element.find("i")
                    if reference_text:
                        self.apartments_data["reference"] = reference_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing reference: {e}")

            try:
                #country
                country_element = details_section.find("span", class_="country")
                if country_element:
                    country_text = country_element.find("i")
                    if country_text:
                        self.apartments_data["country"] = country_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing country: {e}")

            try:
                #province
                province_element = details_section.find("span", class_="province")
                if province_element:
                    province_text = province_element.find("i")
                    if province_text:
                        self.apartments_data["province"] = province_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing province: {e}")

            try:
                #town
                town_element = details_section.find("span", class_="town")
                if town_element:
                    town_text = town_element.find("i")
                    if town_text:
                        self.apartments_data["town"] = town_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing town: {e}")

            try:
                #situation
                situation_element = details_section.find("span", class_="situation")
                if situation_element:
                    situation_text = situation_element.find("i")
                    if situation_text:
                        self.apartments_data["situation"] = situation_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing situation: {e}")

            try:
                #type
                type_element = details_section.find("span", class_="type")
                if type_element:
                    type_text = type_element.find("i")
                    if type_text:
                        self.apartments_data["type"] = type_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing type: {e}")

            try:
                #property_view
                property_view_element = details_section.find("span", class_="property_view")
                if property_view_element:
                    property_view_text = property_view_element.find("i")
                    if property_view_text:
                        self.apartments_data["property_view"] = property_view_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing property_view: {e}")

            try:
                #pool
                pool_element = details_section.find("span", class_="pool")
                if pool_element:
                    pool_text = pool_element.find("i")
                    if pool_text:
                        self.apartments_data["pool"] = pool_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing pool: {e}")

            try:
                #parking
                parking_element = details_section.find("span", class_="parking")
                if parking_element:
                    parking_text = parking_element.find("i")
                    if parking_text:
                        self.apartments_data["parking"] = parking_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing parking: {e}")

            try:
                #build_area
                build_area_element = details_section.find("span", class_="build_area")
                if build_area_element:
                    build_area_text = build_area_element.find("i")
                    if build_area_text:
                        self.apartments_data["build_area"] = build_area_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing build_area: {e}")

            try:
                #plot_area
                plot_area_element = details_section.find("span", class_="plot_area")
                if plot_area_element:
                    plot_area_text = plot_area_element.find("i")
                    if plot_area_text:
                        self.apartments_data["plot_area"] = plot_area_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing plot_area: {e}")

            try:
                #bedrooms
                bedrooms_element = details_section.find("span", class_="bedrooms")
                if bedrooms_element:
                    bedrooms_text = bedrooms_element.find("i")
                    if bedrooms_text:
                        self.apartments_data["bedrooms"] = bedrooms_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing bedrooms: {e}")

            try:
                #bathrooms
                bathrooms_element = details_section.find("span", class_="bathrooms")
                if bathrooms_element:
                    bathrooms_text = bathrooms_element.find("i")
                    if bathrooms_text:
                        self.apartments_data["bathrooms"] = bathrooms_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing bathrooms: {e}")

            try:
                #fees_ibi
                fees_ibi_element = details_section.find("span", class_="fees_ibi")
                if fees_ibi_element:
                    fees_ibi_text = fees_ibi_element.find("i")
                    if fees_ibi_text:
                        self.apartments_data["fees_ibi"] = fees_ibi_text.get_text(strip=True)
            except Exception as e:
                print(f"Error parsing fees_ibi: {e}")
        else:
            print("Warning: details_section not found, skipping property detail extraction")

        try:
            # Description
            description_element = self.html_page.find("span", class_="description text-just")
            if description_element:
                description_text = description_element.find("pre")
            if description_text:
                self.apartments_data["description"] = description_text.get_text(strip=True)
        except:
            print("Error parsing description")

        try:
            # 🚀 ROBUST Gallery Images - Multiple selectors + lazy-loading support
            from urllib.parse import urljoin
            image_urls = []
            
            # Try multiple gallery selectors (Marshall Spain changed DOM structure)
            gallery_selectors = [
                "div.alpha-details-gallery",
                "div.gallery", 
                "div.owl-carousel",
                "div.property-details-gallery",
                "div.property-gallery",
                "div.photos"
            ]
            
            gallery_div = None
            for selector in gallery_selectors:
                gallery_div = self.html_page.find("div", class_=selector.replace("div.", ""))
                if gallery_div:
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
                            full_url = urljoin(self.apartments_data["url"], src)
                            image_urls.append(full_url)
                
                # Extract from <a> tags (lightbox galleries)
                for link in gallery_div.find_all("a", href=True):
                    href = link['href']
                    # Check if href looks like an image
                    if any(href.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                        if href.startswith('http'):
                            image_urls.append(href)
                        else:
                            full_url = urljoin(self.apartments_data["url"], href)
                            image_urls.append(full_url)
                
                # Extract from <source> in <picture> tags
                for source in gallery_div.find_all("source"):
                    srcset = source.get('srcset')
                    if srcset:
                        src = srcset.split(',')[0].split()[0]
                        if src.startswith('http'):
                            image_urls.append(src)
                        else:
                            full_url = urljoin(self.apartments_data["url"], src)
                            image_urls.append(full_url)
            
            # Fallback: Check for og:image if gallery is empty
            if not image_urls:
                og_image = self.html_page.find("meta", property="og:image")
                if og_image and og_image.get('content'):
                    image_urls.append(og_image.get('content'))
            
            # Remove duplicates and limit
            unique_images = list(dict.fromkeys(image_urls))
            self.apartments_data["image_urls"] = unique_images[:20]
            
        except Exception as e:
            print(f"Error parsing gallery images: {e}")
            # Ensure empty array if parsing fails
            self.apartments_data["image_urls"] = []

        try:
            # Enhanced Features - Extract features from various sections (User's superior version)
            features = []
            
            # Method 1: Look for feature lists
            feature_sections = self.html_page.find_all("div", class_="features") or \
                              self.html_page.find_all("ul", class_="feature-list") or \
                              self.html_page.find_all("div", class_="property-features")
            
            for section in feature_sections:
                items = section.find_all("li") or section.find_all("span", class_="feature")
                for item in items:
                    feature_text = item.get_text(strip=True)
                    if feature_text and len(feature_text) > 2:
                        features.append(feature_text)
            
            # Method 2: Original approach as fallback
            features_heading = self.html_page.find("span", class_="features")
            if features_heading:
                features_ul = features_heading.find_next("ul")
                if features_ul:
                    features.extend([li.get_text(strip=True) for li in features_ul.find_all("li")])
            
            # Method 3: Extract from property details - look for key characteristics
            if details_section:
                detail_spans = details_section.find_all("span")
                for span in detail_spans:
                    # Check if this span contains feature information
                    span_class = span.get("class", [])
                    if any(feature_type in span_class for feature_type in ["feature", "amenity", "characteristic"]):
                        feature_text = span.get_text(strip=True)
                        if feature_text and len(feature_text) > 2:
                            features.append(feature_text)
            
            # Remove duplicates while preserving order
            self.apartments_data["features"] = list(dict.fromkeys(features))
            
        except Exception as e:
            print(f"Error parsing features: {e}")

        try:
            # Enhanced Amenities - Extract amenities from various sections (User's superior version)
            amenities = []
            
            # Method 1: Look for amenity sections
            amenity_sections = self.html_page.find_all("div", class_="amenities") or \
                              self.html_page.find_all("div", class_="property-amenities") or \
                              self.html_page.find_all("ul", class_="amenity-list")
            
            for section in amenity_sections:
                items = section.find_all("li") or section.find_all("span", class_="amenity")
                for item in items:
                    amenity_text = item.get_text(strip=True)
                    if amenity_text and len(amenity_text) > 2:
                        amenities.append(amenity_text)
            
            # Method 2: Original approach as fallback
            amenities_heading = self.html_page.find("span", class_="amenities")
            if amenities_heading:
                amenities_ul = amenities_heading.find_next("ul")
                if amenities_ul:
                    amenities.extend([li.get_text(strip=True) for li in amenities_ul.find_all("li")])
            
            # Method 3: Extract from icons or symbols that might indicate amenities
            amenity_icons = self.html_page.find_all("i", class_=lambda x: x and ("pool" in x.lower() or "parking" in x.lower() or "garden" in x.lower()))
            for icon in amenity_icons:
                parent = icon.find_parent()
                if parent:
                    amenity_text = parent.get_text(strip=True)
                    if amenity_text and len(amenity_text) > 2 and len(amenity_text) < 50:
                        amenities.append(amenity_text)
            
            # Remove duplicates while preserving order
            self.apartments_data["amenities"] = list(dict.fromkeys(amenities))
            
        except Exception as e:
            print(f"Error parsing amenities: {e}")


        try:
            # Enhanced HTML Card - Extract the main property card HTML for display purposes (User's version)
            property_card = self.html_page.find("div", class_="property-card") or \
                           self.html_page.find("div", class_="alpha-details one-column mts mb") or \
                           self.html_page.find("div", class_="property-info")
            
            if property_card:
                # Clean up the HTML - remove scripts and unnecessary elements
                for script in property_card.find_all("script"):
                    script.decompose()
                for style in property_card.find_all("style"):
                    style.decompose()
                
                self.apartments_data["html_card"] = str(property_card)[:5000]  # Limit HTML size
                
        except Exception as e:
            print(f"Error extracting HTML card: {e}")
            # Fallback to generate HTML card if extraction fails
            self.generate_html_card()
        
        if not self.apartments_data.get("html_card"):
            # Generate HTML card as fallback
            self.generate_html_card()

        # Enhanced Cleanup - User's superior version
        for key, value in self.apartments_data.items():
            if isinstance(value, str):
                self.apartments_data[key] = value.strip() if value else None

        self.apartments_data = {
            k: (
                [i for i in v if i is not None and i != []] if isinstance(v, list)
                else {kk: vv for kk, vv in v.items() if vv is not None and vv != []} if isinstance(v, dict)
                else v
            )
            for k, v in self.apartments_data.items()
            if v is not None and v != []
        }

    def generate_html_card(self):
        """Generate HTML card for the property"""
        try:
            # Build image section
            image_html = ""
            if self.apartments_data.get("images") and len(self.apartments_data["images"]) > 0:
                image_html = f'<img src="{self.apartments_data["images"][0]}" alt="Property Image" style="width:100%; height:200px; object-fit:cover; border-radius:8px 8px 0 0;">'
            elif self.apartments_data.get("image_urls") and len(self.apartments_data["image_urls"]) > 0:
                image_html = f'<img src="{self.apartments_data["image_urls"][0]}" alt="Property Image" style="width:100%; height:200px; object-fit:cover; border-radius:8px 8px 0 0;">'
            else:
                image_html = '<div style="width:100%; height:200px; background:#f5f5f5; display:flex; align-items:center; justify-content:center; border-radius:8px 8px 0 0; color:#999;">No Image Available</div>'
            
            # Build property details
            title = self.apartments_data.get("type", "Property") or "Property"
            location = f"{self.apartments_data.get('town', '')}, {self.apartments_data.get('province', '')}".strip(', ')
            price = self.apartments_data.get("price", "Price on request")
            reference = self.apartments_data.get("reference", "N/A")
            bedrooms = self.apartments_data.get("bedrooms", "")
            bathrooms = self.apartments_data.get("bathrooms", "")
            area = self.apartments_data.get("build_area", "")
            
            # Build features/amenities
            features_list = []
            if bedrooms:
                features_list.append(f"{bedrooms} bed")
            if bathrooms:
                features_list.append(f"{bathrooms} bath")
            if area:
                features_list.append(f"{area}m²")
            
            features_html = " • ".join(features_list) if features_list else ""
            
            # Generate complete HTML card
            html_card = f"""
            <div style="border:1px solid #e5e5e5; border-radius:8px; overflow:hidden; box-shadow:0 2px 4px rgba(0,0,0,0.1); max-width:300px; font-family:Arial,sans-serif;">
                {image_html}
                <div style="padding:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:start; margin-bottom:8px;">
                        <h3 style="margin:0; font-size:16px; font-weight:600; color:#1a1a1a;">{title}</h3>
                        <span style="background:#ff6b35; color:white; padding:2px 8px; border-radius:4px; font-size:12px; font-weight:500;">{reference}</span>
                    </div>
                    <p style="margin:0 0 8px 0; color:#666; font-size:14px;">{location}</p>
                    <div style="font-size:18px; font-weight:700; color:#ff6b35; margin-bottom:8px;">{price}</div>
                    {f'<div style="color:#888; font-size:12px;">{features_html}</div>' if features_html else ''}
                    <div style="margin-top:12px;">
                        <a href="{self.apartments_data.get('url', '#')}" target="_blank" style="background:#ff6b35; color:white; padding:8px 16px; text-decoration:none; border-radius:4px; font-size:14px; font-weight:500; display:inline-block;">View Details</a>
                    </div>
                </div>
            </div>
            """
            
            self.apartments_data["html_card"] = html_card.strip()
            
        except Exception as e:
            print(f"Error generating HTML card: {e}")
            self.apartments_data["html_card"] = f'<div style="padding:16px; border:1px solid #ccc; border-radius:8px;">Property: {self.apartments_data.get("reference", "Unknown")}</div>'


    def save_to_json(self, filename: str = "property_data.json"):
        """Save property to JSON file and stream to Node.js service for immediate import - Enhanced User Version"""
        try:
            # Read existing data
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            except FileNotFoundError:
                data = []
            except json.JSONDecodeError:
                print(f"Warning: {filename} contains invalid JSON, starting fresh")
                data = []

            # Check if property already exists (avoid duplicates)
            property_reference = self.apartments_data.get("reference")
            if property_reference:
                # Remove existing property with same reference
                data = [prop for prop in data if prop.get("reference") != property_reference]

            # Add new property
            data.append(self.apartments_data)

            # Write back to file
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # 🚀 STREAMING OUTPUT: Send property data to Node.js service for real-time updates
            print(f"PROPERTY:{json.dumps(self.apartments_data)}", flush=True)
            
            print(f"Property {property_reference or 'UNKNOWN'} saved successfully to {filename}")

        except Exception as e:
            print(f"Error saving property data: {e}")

    def print_data(self):
        """Print formatted property data for debugging - User's Enhanced Version"""
        print("\n" + "="*50)
        print(f"PROPERTY: {self.apartments_data.get('reference', 'UNKNOWN')}")
        print("="*50)
        for key, value in self.apartments_data.items():
            if key not in ['html_card'] and value:  # Skip HTML card and empty values
                if isinstance(value, list):
                    print(f"{key.upper()}: {len(value)} items")
                    for item in value[:3]:  # Show first 3 items
                        print(f"  - {item}")
                    if len(value) > 3:
                        print(f"  ... and {len(value) - 3} more")
                else:
                    display_value = str(value)[:100]
                    if len(str(value)) > 100:
                        display_value += "..."
                    print(f"{key.upper()}: {display_value}")
        print("="*50 + "\n")