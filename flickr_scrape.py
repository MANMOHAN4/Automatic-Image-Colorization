#!/usr/bin/env python
import requests
import string
import os
import util
from atomicfile import AtomicFile
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Ensure project directories exist
util.ensure_project_dirs()

# Get API key from environment variable
FLICKR_API_KEY = os.getenv('FLICKR_API_KEY')
if not FLICKR_API_KEY:
    raise ValueError(
        "FLICKR_API_KEY not found in environment variables. "
        "Please create a .env file with your Flickr API key. "
        "See .env.example for template."
    )

# URL template for a Flickr image
photo_url = string.Template("https://farm${farmid}.staticflickr.com/${serverid}/${id}_${secret}.jpg")

# Page counter
page = 1

print(f"Starting image download using Flickr API...")
print(f"Images will be saved to: data/original/")

while True:
    try:
        # Search for images with the desired tags
        print(f"Fetching page {page}...")
        r = requests.get('https://api.flickr.com/services/rest/', params={
            'method': 'flickr.photos.search',
            'format': 'json',
            'nojsoncallback': 1,
            'api_key': FLICKR_API_KEY,
            'tags': 'yellowstone,landscape',
            'tag_mode': 'all',
            'page': page,
            'per_page': 50,  # Get more images per request
        }, timeout=30)
        
        r.raise_for_status()
        json_data = r.json()
        
        if 'photos' not in json_data:
            print("Error: Invalid API response. Check your API key.")
            break
            
        photos = json_data['photos']['photo']
        if not photos:
            print(f"No more photos found on page {page}")
            break

        for photo in photos:
            file_path = os.path.join("data", "original", photo['id'] + '.jpg')
            url = photo_url.substitute(
                farmid=photo['farm'], 
                serverid=photo['server'], 
                id=photo['id'], 
                secret=photo['secret']
            )

            if not os.path.isfile(file_path):
                print(f"Downloading {url} to {file_path}...")
                try:
                    photo_req = requests.get(url, stream=True, timeout=30)
                    photo_req.raise_for_status()
                    
                    with AtomicFile(file_path, 'wb') as fd:
                        for chunk in photo_req.iter_content(chunk_size=1024):
                            if chunk:
                                fd.write(chunk)
                                
                except requests.RequestException as e:
                    print(f"Error downloading {url}: {e}")
                    continue
            else:
                print(f"{file_path} already exists...")

        # Check if we've reached the last page
        if page >= json_data['photos']['pages']:
            print(f"Completed! Downloaded images from {page} pages.")
            break
            
        page += 1
        
    except requests.RequestException as e:
        print(f"Error fetching page {page}: {e}")
        break
    except KeyboardInterrupt:
        print(f"\nDownload interrupted by user. Downloaded {page-1} pages.")
        break
    except Exception as e:
        print(f"Unexpected error on page {page}: {e}")
        break

# Count downloaded images
image_count = len([f for f in os.listdir("data/original") if f.lower().endswith('.jpg')])
print(f"Total images in dataset: {image_count}")
