import requests, json
from bs4 import BeautifulSoup
import time
import re  # Add missing import
from random import randint


from listing_classes import Property

def get_current_page_listings(html_page):
    
    # Get propeties in the current first page. 

    properties_three_columns = html_page.find("div", class_="three-columns")

    all_references = properties_three_columns.find_all("span", class_="reference")

    properties_hover_objects = properties_three_columns.find_all("div", class_="alpha-hover-fade")

    properties_details = {}

    for reference, property in zip(all_references, properties_hover_objects):

        reference_text = reference.get_text(strip=True)

        property_link = property.find("a").get("href")

        properties_details[reference_text] = property_link

    print(f"Properties found in the current page: {len(properties_details)}")

    return properties_details

def get_total_results(html_page):
    """Extract total results count from Marshall Spain page"""
    try:
        # Look for "View XXXX results" button
        search_button = html_page.find("input", {"name": "submit", "id": "search"})
        if search_button and search_button.get("value"):
            button_text = search_button.get("value")  # "View 2571 results"
            match = re.search(r'View\s+(\d+)\s+results', button_text)
            if match:
                total_results = int(match.group(1))
                print(f"Total results found: {total_results}")
                return total_results
        
        # Fallback: Look for "Showing X-Y of Z results" text
        text_elements = html_page.find_all(text=True)
        for text in text_elements:
            match = re.search(r'of\s+(\d+)\s+results', text, re.IGNORECASE)
            if match:
                total_results = int(match.group(1))
                print(f"Total results found (fallback): {total_results}")
                return total_results
                
    except Exception as e:
        print(f"Could not extract total results: {e}")
    
    return None

def get_no_pages(html_page):
    
    #pull total number of pages
    pages_bar = html_page.find("div", class_="property_pagination mb")

    buttons = pages_bar.find_all("a", class_="page-numbers")

    max_pages = 0
    for button in buttons:
        text = button.get_text(strip=True)
        
        try:
            if int(text) > max_pages:
                max_pages = int(text)
        except ValueError:
            continue

    print(f"Max pages: {max_pages}")
    
    return max_pages

def get_references(json_file: str = "property_data.json") -> list:
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Extract all references using list comprehension
            references = [property['reference'] for property in data if 'reference' in property]
            return references
    except Exception as e:
        print(f"Error reading JSON file: {e}")
        return []


def pull_data_to_json_database(url, headers, json_path):
    property = Property(url, headers)
    property.pull_data()
    property.save_to_json(json_path)


def normalize_reference(reference: str) -> str:
    """Normalize reference for consistent comparison - remove all non-alphanumerics"""
    if not reference:
        return ""
    # Only keep alphanumeric characters and convert to uppercase
    normalized = re.sub(r'[^A-Z0-9]', '', reference.strip().upper())
    return normalized

def handle_current_page(properties_details, current_database_references, headers, json_file: str = "property_data.json"):
    
    # Normalize current database references for comparison
    normalized_db_refs = {normalize_reference(ref) for ref in current_database_references}
    
    new_properties = 0
    existing_properties = 0
    
    for reference, link in properties_details.items():
        normalized_ref = normalize_reference(reference)
        
        # Only process NEW properties to avoid wasting time on duplicates
        if normalized_ref not in normalized_db_refs:
            pull_data_to_json_database(link, headers, json_file)
            new_properties += 1
            # Short sleep only for new properties
            time.sleep(randint(0, 1))  # Reduced delay for efficiency
        else:
            print(f"Property {reference} already exists, skipping")
            existing_properties += 1
            # No sleep for existing properties - maximum speed!
    
    print(f"Page processed: {new_properties} new, {existing_properties} existing")
    return new_properties

def delete_property_by_reference(reference: str, json_file: str = "property_data.json") -> bool:
    """
    Delete a property from the JSON file by its reference number.
    
    Args:
        reference (str): The reference number of the property to delete
        json_file (str): Path to the JSON file
        
    Returns:
        bool: True if property was found and deleted, False otherwise
    """
    try:
        # Read existing data
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Find and remove the property
        initial_length = len(data)
        data = [prop for prop in data if prop.get('reference') != reference]
        
        # If property was found and removed
        if len(data) < initial_length:
            # Write back to file
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Property with reference {reference} deleted successfully")
            return True
        else:
            print(f"Property with reference {reference} not found")
            return False
            
    except Exception as e:
        print(f"Error deleting property: {e}")
        return False

def crawl_marshall_website(url = "https://marshallsspain.com/search-results/", headers = None, start_page=1, end_page=None, progress_callback=None, stop_signal=None):

    json_database = "property_data.json"
    state_file = "scraper_state.json"
    
    current_database_references = get_references(json_database)
    references_current_crawler = []
    
    # Get total pages - always fetch page 1 to determine total pages
    try:
        response = requests.get(url, headers = headers)
        response.raise_for_status()
        html_page = BeautifulSoup(response.content, "html.parser")
        no_pages = get_no_pages(html_page)
        total_results = get_total_results(html_page)  # Get the 2.571 count!
        
        # Update state file with total pages AND total results
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            state = {}
        
        state.update({
            "totalPages": no_pages,
            "totalResults": total_results,  # Store the 2.571 target!
            "inProgress": True,
            "lastRunAt": time.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        })
        
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
            
    except requests.RequestException as e:
        print(f"Error fetching the URL: {e}")
        return None
    except Exception as e:
        print(f"Error parsing the page: {e}")
        return None
    
    # Determine end page
    if end_page is None:
        end_page = no_pages
    else:
        end_page = min(end_page, no_pages)
    
    # Process pages starting from start_page
    for page in range(start_page, end_page + 1):
        # Check for stop signal
        if stop_signal and not stop_signal():
            print("Scraping stopped by user request")
            break
            
        if page == 1:
            print(f"Currently on page 1")
            # Use already fetched page 1 data
            properties_details = get_current_page_listings(html_page)
        else:
            print(f"Currently on page: {page}")
            next_page_url = f"https://marshallsspain.com/search-results/page/{page}/"
            
            try:
                response = requests.get(next_page_url, headers = headers)
                response.raise_for_status()
                html_page = BeautifulSoup(response.content, "html.parser")
                properties_details = get_current_page_listings(html_page)
                
            except requests.RequestException as e:
                print(f"Error fetching page {page}: {e}")
                continue
            except Exception as e:
                print(f"Error parsing page {page}: {e}")
                continue
        
        # Progress callback integration
        if progress_callback:
            progress = int((page / end_page) * 100)
            progress_callback(progress, f"Processing page {page} of {end_page}", page, end_page, len(current_database_references) + len(references_current_crawler))
        
        # Process properties from current page - only count NEW properties
        references_current_crawler += list(properties_details.keys())
        new_properties_count = handle_current_page(properties_details, current_database_references, headers, json_database)
        
        # Update total property references with new ones only
        if new_properties_count > 0:
            current_database_references.extend([ref for ref in properties_details.keys() 
                                              if normalize_reference(ref) not in {normalize_reference(r) for r in current_database_references}])
        
        # Improved page detection: only stop after multiple consecutive low pages
        properties_found_on_page = len(properties_details)
        expected_properties_per_page = 15  # Normal pages have ~15 properties
        
        # Track consecutive low pages to avoid false stops
        low_page_threshold = expected_properties_per_page * 0.4  # Less than 40% of expected
        
        if properties_found_on_page < low_page_threshold:
            print(f"Found only {properties_found_on_page} properties on page {page}, which is low (expected ~{expected_properties_per_page})")
            # Only stop if we're near the expected end
            if page > (end_page * 0.9):  # Only stop if we're in the last 10% of pages
                print(f"Near end of scraping at page {page}/{end_page} - stopping due to low property count")
                
                # Mark as completed in state file
                try:
                    with open(state_file, 'r') as f:
                        state = json.load(f)
                    state["lastProcessedPage"] = page
                    state["inProgress"] = False
                    with open(state_file, 'w') as f:
                        json.dump(state, f, indent=2)
                    print(f"Scraping completed early at page {page} due to low property count")
                except Exception as e:
                    print(f"Warning: Could not update final state: {e}")
                
                return  # Exit the scraping function early
            else:
                print(f"Low property count but continuing - only {page}/{end_page} pages processed")
        
        # Update state file after each page (normal flow)
        try:
            with open(state_file, 'r') as f:
                state = json.load(f)
            state["lastProcessedPage"] = page
            with open(state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not update state file: {e}")
        
        # Add small delay to be respectful
        time.sleep(randint(1, 3))
    
    # Mark as completed when all pages processed
    try:
        with open(state_file, 'r') as f:
            state = json.load(f)
        state["inProgress"] = False
        state["completedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"Warning: Could not update final state: {e}")
    
    print(f"Total properties found in this scraper session: {len(references_current_crawler)}")
    print("Scraping session completed successfully.")