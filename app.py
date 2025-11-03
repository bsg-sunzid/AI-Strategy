import csv
import glob
import json
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

# Slack authentication
SLACK_TOKEN_XOXC = os.getenv('SLACK_TOKEN_XOXC', '')
SLACK_TOKEN_XOXD = os.getenv('SLACK_TOKEN_XOXD', '')
WORKSPACE_ID = os.getenv('WORKSPACE_ID', '')

# Paths
BASE_PATH = "/home/sunzid/Downloads/AI Strategy/Slack pm"
SAVE_DIR = "/home/sunzid/Downloads/AI Strategy/report"
OUTPUT_PATH = os.path.join(SAVE_DIR, "combined_results.csv")


def get_slack_headers():
    if not SLACK_TOKEN_XOXC or not SLACK_TOKEN_XOXD:
        return None
    
    headers = {
        "Authorization": f"Bearer {SLACK_TOKEN_XOXC}",
        "Cookie": f"d={SLACK_TOKEN_XOXD};",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }
    return headers


def get_user_profile(user_id):
    """Fetch user profile from Slack API"""
    headers = get_slack_headers()
    if not headers:
        return None
    
    url = "https://slack.com/api/users.profile.get"
    data = {
        "token": SLACK_TOKEN_XOXC,
        "user": user_id
    }
    
    try:
        response = requests.post(url, headers=headers, data=data, timeout=10)
        result = response.json()
        
        if result.get('ok'):
            return result
        else:
            print(f"  ⚠️  API Error for {user_id}: {result.get('error')}")
            return None
    except Exception as e:
        print(f"  ⚠️  Request failed for {user_id}: {e}")
        return None


def extract_linkedin_url(profile_data):
    """Extract LinkedIn URL from profile"""
    if not profile_data or not profile_data.get('ok'):
        return None
    
    linkedin_urls = []
    profile = profile_data.get('profile', {})
    
    # Check custom fields
    fields = profile.get('fields', {})
    if fields:
        for field_id, field_data in fields.items():
            value = field_data.get('value', '')
            label = field_data.get('label', '')
            
            if 'linkedin' in value.lower() or 'linkedin' in label.lower():
                urls = re.findall(r'https?://(?:www\.)?linkedin\.com/[\w\-/]+', value)
                if urls:
                    linkedin_urls.extend(urls)
    
    # Check status text
    status_text = profile.get('status_text', '')
    if 'linkedin.com' in status_text.lower():
        urls = re.findall(r'https?://(?:www\.)?linkedin\.com/[\w\-/]+', status_text)
        if urls:
            linkedin_urls.extend(urls)
    
    # Check other profile fields
    for key in ['display_name', 'real_name', 'title', 'phone']:
        value = profile.get(key, '')
        if value and 'linkedin.com' in str(value).lower():
            urls = re.findall(r'https?://(?:www\.)?linkedin\.com/[\w\-/]+', str(value))
            if urls:
                linkedin_urls.extend(urls)
    
    return linkedin_urls[0] if linkedin_urls else None


def extract_records_from_json(base_path, fetch_linkedin=False):
    """Extract records from JSON files with optional LinkedIn fetching"""
    json_files = glob.glob(os.path.join(base_path, "*.json"))
    if not json_files:
        print(f"No JSON files found in {base_path}")
        return []

    print(f"Found {len(json_files)} JSON file(s) to process")
    all_records = []

    for json_file in sorted(json_files):
        print(f"Processing: {os.path.basename(json_file)}")
        
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Handle data structure variations
            if isinstance(data, dict) and 'results' in data:
                data = data['results']
            elif isinstance(data, dict):
                data = [data]

            for item in data:
                profile = item.get('profile', {})
                user_id = item.get('id', '')
                
                record = {
                    'id': user_id,
                    'Name': item.get('name', ''),
                    'Title': profile.get('title', ''),
                    'Phone': profile.get('phone', ''),
                    'First Name': profile.get('first_name', ''),
                    'Last Name': profile.get('last_name', ''),
                    'LinkedIn': ''
                }
                
                # Fetch LinkedIn URL if enabled
                if fetch_linkedin and user_id:
                    print(f"  Fetching LinkedIn for: {record['Name'] or user_id}")
                    profile_data = get_user_profile(user_id)
                    linkedin_url = extract_linkedin_url(profile_data)
                    if linkedin_url:
                        record['LinkedIn'] = linkedin_url
                        print(f"    ✓ Found: {linkedin_url}")
                    else:
                        print(f"    - No LinkedIn found")
                
                all_records.append(record)
            
            print(f"  - Extracted {len(data)} record(s)")

        except json.JSONDecodeError:
            print(f"  - Error: Invalid JSON format in {json_file}")
        except Exception as e:
            print(f"  - Error processing {json_file}: {e}")

    return all_records


def write_records_to_csv(records, csv_filepath):
    """Write records to CSV file"""
    if not records:
        print("\n✗ No records found to write")
        return

    headers = ['id', 'Name', 'Title', 'Phone', 'First Name', 'Last Name', 'LinkedIn']

    with open(csv_filepath, 'w', newline='', encoding='utf-8') as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(records)

    print(f"\n Successfully created {csv_filepath}")
    print(f" Total records processed: {len(records)}")


def process_all_json_files(base_path, csv_filepath, fetch_linkedin=False):
    """Process all JSON files and create CSV"""
    print("\n" + "="*60)
    print("Starting JSON to CSV conversion")
    if fetch_linkedin:
        print("LinkedIn fetching: ENABLED")
    else:
        print("LinkedIn fetching: DISABLED")
    print("="*60 + "\n")
    
    records = extract_records_from_json(base_path, fetch_linkedin)
    write_records_to_csv(records, csv_filepath)


if __name__ == "__main__":
    try:
        FETCH_LINKEDIN = True
        process_all_json_files(BASE_PATH, OUTPUT_PATH, fetch_linkedin=FETCH_LINKEDIN)
        
    except Exception as exception:
        print(f"Error: {exception}")

