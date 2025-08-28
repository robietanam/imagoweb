import requests
from bs4 import BeautifulSoup
import time
import argparse
import sys
from urllib.parse import urljoin, quote_plus
import json
import os
import random
from utils import safe_filename, USER_AGENTS


class WebParser:
    def __init__(self, base_url="https://www.detik.com"):
        self.base_url = base_url
        self.session = requests.Session()

        # User Agent sebagai Chrome agar (JANGAN DIRUBAH)
        self.session.headers.update({
            "User-Agent": random.choice(USER_AGENTS),
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive"
        })
    
    def fetch_page(self, url):
        """Fetch web page dan return BeautifulSoup object"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            return soup
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error fetching {url}: {e}")
            return None
    
    
    def search_detik(self, query, num_results: int | None = None) -> list[dict] :
        """Search Detik.com and return results"""
        
        search_url = f"https://www.detik.com/search/searchall?query={quote_plus(query)}"
        soup = self.fetch_page(search_url)
        if not soup:
            return []
        
        results = []

        searchs = soup.select('.list-content__item')
        if num_results is not None and num_results > 0:
            searchs = searchs[:num_results]
            
        for result in searchs:
            try:
                title_elem = result.select_one('.media__title')
                link_elem = result.select_one('a[href]')
                
                if title_elem and link_elem:
                    title = title_elem.get_text(strip=True)
                    link = urljoin(self.base_url, link_elem['href'])
                    
                    results.append({
                        'title': title,
                        'link': link
                    })
            except Exception as e:
                continue
        
        return results
    
    def extract_article_details(self, url):
        """Extract informasi artikel"""
        soup = self.fetch_page(url)
        if not soup:
            return None
        
        details = {
            'title': '',
            'link': url,
            'image': '',
            'body': '',
            'pub_time': ''
        }
        
        # Extract title
        title_selectors = ['h1', '.detail__title', '.read__title', 'title']
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                details['title'] = title_elem.get_text(strip=True)
                print("title :", details['title'])
                break
        
        details['image'] = self.parse_images(soup, url)
        
        # Extract body text
        elements = soup.select('.detail__body')
        body_texts = []
        for elem in elements:
            for unwanted in elem.select('.aevp, .noncontent, .sisip_video_ds, script, style'):
                unwanted.decompose()
            text = elem.get_text(strip=True)
            body_texts.append(text)
        
        details['body'] = ' '.join(body_texts) 
        
        # Extract publication time
        time_selectors = [
            'time', '.detail__date', '.read__time', 
            '[datetime]', '.timestamp', '.date'
        ]
        for selector in time_selectors:
            time_elem = soup.select_one(selector)
            if time_elem:
                details['pub_time'] = time_elem.get_text(strip=True)
                break
        
        return details
    
    
    def parse_images(self, soup, base_url=None):
        """Extract url gambar"""
        if base_url is None:
            base_url = self.base_url
            
        images = []
        for img in soup.find_all('img', src=True):
            src = img['src']
            full_url = urljoin(base_url, src)
            alt_text = img.get('alt', 'No alt text')
            
            images.append({
                'url': full_url,
                'alt': alt_text
            })
        
        return images 

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser(description='Web scraper with search functionality')
    parser.add_argument('query', help='Search query to look for')
    parser.add_argument('--limit', type=int, default=None, 
                       help='limit result (default: None)')
    parser.add_argument('--output_dir', type=str, default='results', 
                       help='folder json output') 
    
    
    args = parser.parse_args()
    
    # Initialize the web parser
    web_parser = WebParser()
    
    search_results = web_parser.search_detik(args.query, args.limit)
    
    if not search_results:
        print("Pencarian tidak ditemukan!")
        return
    
    # Display results
    for i, result in enumerate(search_results, 1):
        print(f"{i}. {result['title']}")
        print(f"{result['link']}")
        
        print(f"Mengekstrak detail....")
        details = web_parser.extract_article_details(result['link'])

        if details:
            
            os.makedirs(args.output_dir, exist_ok=True)
            filename = safe_filename(result['title']) + ".json"   # kasih ekstensi aman
            filepath = os.path.join(args.output_dir, filename)
            with open(filepath, "w+") as file:
                json.dump(details, file)
        else:
            print(f"Tidak dapat mengekstrak data dari artikel")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n Interupt auto keluar")
        sys.exit(0)
    except Exception as e:
        print(f"\n Telah terjadi error: {e}")
        sys.exit(1)

