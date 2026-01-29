from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Set, Dict
import re
from datetime import datetime
import asyncio
import httpx
from parsel import Selector
from urllib.parse import urljoin, urlparse
from collections import deque
import time
import random
import xml.etree.ElementTree as ET
from selectolax.parser import HTMLParser
import phonenumbers
from email_validator import validate_email, EmailNotValidError
import trafilatura
from fake_useragent import UserAgent
import instaloader
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Instagram & Website Analyzer - PRODUCTION")

# User Agent Generator
ua = UserAgent()

# Models
class InstagramRequest(BaseModel):
    username: str

class WebsiteRequest(BaseModel):
    url: str
    max_pages: Optional[int] = 25

class InstagramResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    username: str
    full_name: str
    biography: str
    profile_pic_url: str
    profile_url: str
    followers: int
    following: int
    posts_count: int
    engagement_rate: float
    last_posted_date: Optional[str] = None
    is_verified: bool
    is_private: bool
    external_url: Optional[str] = None
    is_business: bool
    category: Optional[str] = None
    
class WebsiteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    url: str
    emails: List[str]
    phone_numbers: List[Dict[str, str]]
    social_media: Dict[str, List[str]]
    page_load_time: float
    pages_crawled: int
    sitemap_found: bool
    word_count: int
    has_contact_page: bool
    main_content: Optional[str] = None


# ========================================
# INSTAGRAM - INSTALOADER (NO LOGIN)
# ========================================

def get_instagram_info(username: str) -> dict:
    """
    Instagram scraper using instaloader - NO LOGIN REQUIRED
    """
    try:
        logger.info(f"Fetching Instagram profile: {username}")
        
        # Create instaloader instance
        L = instaloader.Instaloader()
        
        # Disable download (we only want data)
        L.download_pictures = False
        L.download_videos = False
        L.download_video_thumbnails = False
        L.download_geotags = False
        L.download_comments = False
        L.save_metadata = False
        
        # Get profile
        profile = instaloader.Profile.from_username(L.context, username)
        
        # Extract data
        username_val = profile.username
        full_name = profile.full_name or ""
        biography = profile.biography or ""
        profile_pic_url = profile.profile_pic_url
        followers = profile.followers
        following = profile.followees
        posts_count = profile.mediacount
        is_verified = profile.is_verified
        is_private = profile.is_private
        external_url = profile.external_url or ""
        is_business = profile.is_business_account
        category = profile.business_category_name or ""
        
        # Calculate engagement rate
        engagement_rate = 0.0
        last_posted = None
        
        try:
            if not is_private and posts_count > 0:
                posts = list(profile.get_posts())[:12]  # Get last 12 posts
                
                if posts and followers > 0:
                    total_likes = 0
                    total_comments = 0
                    
                    for post in posts:
                        total_likes += post.likes
                        total_comments += post.comments
                    
                    avg_engagement = (total_likes + total_comments) / len(posts)
                    engagement_rate = (avg_engagement / followers) * 100
                    
                    # Get last post date
                    if posts:
                        last_posted = posts[0].date_utc.strftime("%Y-%m-%d %H:%M:%S")
        except Exception as e:
            logger.warning(f"Could not fetch posts: {e}")
        
        return {
            "username": username_val,
            "full_name": full_name,
            "biography": biography,
            "profile_pic_url": profile_pic_url,
            "profile_url": f"https://www.instagram.com/{username}/",
            "followers": followers,
            "following": following,
            "posts_count": posts_count,
            "engagement_rate": round(engagement_rate, 2),
            "last_posted_date": last_posted,
            "is_verified": is_verified,
            "is_private": is_private,
            "external_url": external_url,
            "is_business": is_business,
            "category": category
        }
        
    except instaloader.exceptions.ProfileNotExistsException:
        raise HTTPException(
            status_code=404,
            detail=f"Instagram profile @{username} does not exist"
        )
    except instaloader.exceptions.ConnectionException as e:
        raise HTTPException(
            status_code=500,
            detail=f"Connection error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Instagram error: {type(e).__name__}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching Instagram data: {str(e)}"
        )


# ========================================
# WEBSITE CRAWLER - HTTPX + PARSEL + SCRAPY LOGIC
# ========================================

async def find_sitemap(base_url: str) -> List[str]:
    """Find and parse sitemap using httpx"""
    sitemap_urls = []
    parsed = urlparse(base_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    
    paths = [
        '/sitemap.xml',
        '/sitemap_index.xml',
        '/sitemap1.xml',
        '/sitemap-index.xml',
        '/post-sitemap.xml',
        '/page-sitemap.xml',
        '/robots.txt'
    ]
    
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        for path in paths:
            try:
                url = base + path
                response = await client.get(url, headers={'User-Agent': ua.random})
                
                if response.status_code == 200:
                    content = response.text
                    
                    if path == '/robots.txt':
                        for line in content.split('\n'):
                            if line.lower().startswith('sitemap:'):
                                sitemap_url = line.split(':', 1)[1].strip()
                                sitemap_urls.append(sitemap_url)
                    else:
                        try:
                            root = ET.fromstring(content)
                            for elem in root.iter():
                                if 'loc' in elem.tag and elem.text:
                                    sitemap_urls.append(elem.text)
                        except:
                            continue
                    
                    if sitemap_urls:
                        break
            except:
                continue
    
    return sitemap_urls[:30]


def validate_email_address(email: str) -> bool:
    """Validate email using email-validator"""
    try:
        validate_email(email, check_deliverability=False)
        return True
    except EmailNotValidError:
        return False


def parse_phone_number(phone: str, region: str = "QA") -> Optional[Dict[str, str]]:
    """Parse and validate phone number using phonenumbers"""
    try:
        # Clean phone number
        phone_clean = re.sub(r'[^\d+]', '', phone)
        
        # Try parsing
        number = phonenumbers.parse(phone_clean, region)
        
        if phonenumbers.is_valid_number(number):
            return {
                "raw": phone,
                "formatted": phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
                "country": phonenumbers.region_code_for_number(number),
                "type": phonenumbers.number_type(number)
            }
    except:
        pass
    
    return None


async def extract_page_data(url: str, html: str) -> Dict:
    """Extract data from a single page using multiple methods"""
    data = {
        "emails": set(),
        "phones": set(),
        "social": {
            "facebook": [], "twitter": [], "linkedin": [],
            "instagram": [], "youtube": [], "tiktok": []
        },
        "text": "",
        "is_contact_page": False
    }
    
    # Check if contact page
    url_lower = url.lower()
    if any(word in url_lower for word in ['contact', 'about', 'team', 'connect']):
        data["is_contact_page"] = True
    
    # Method 1: Trafilatura for main content
    try:
        extracted = trafilatura.extract(html, include_comments=False, include_tables=False)
        if extracted:
            data["text"] = extracted
    except:
        pass
    
    # Method 2: Selectolax for fast parsing
    try:
        tree = HTMLParser(html)
        
        # Extract text if trafilatura failed
        if not data["text"]:
            for tag in tree.css('script, style, header, footer, nav'):
                tag.decompose()
            data["text"] = tree.body.text(separator=' ', strip=True) if tree.body else ""
        
        # Extract emails from mailto
        for link in tree.css('a[href^="mailto:"]'):
            email = link.attributes.get('href', '').replace('mailto:', '').split('?')[0]
            if email and validate_email_address(email):
                data["emails"].add(email)
        
        # Extract phones from tel
        for link in tree.css('a[href^="tel:"]'):
            phone = link.attributes.get('href', '').replace('tel:', '').strip()
            data["phones"].add(phone)
        
        # Extract social media
        for link in tree.css('a[href]'):
            href = link.attributes.get('href', '').lower()
            if 'facebook.com' in href or 'fb.com' in href:
                data["social"]["facebook"].append(href)
            elif 'twitter.com' in href or 'x.com' in href:
                data["social"]["twitter"].append(href)
            elif 'linkedin.com' in href:
                data["social"]["linkedin"].append(href)
            elif 'instagram.com' in href:
                data["social"]["instagram"].append(href)
            elif 'youtube.com' in href or 'youtu.be' in href:
                data["social"]["youtube"].append(href)
            elif 'tiktok.com' in href:
                data["social"]["tiktok"].append(href)
    
    except Exception as e:
        logger.warning(f"Selectolax error: {e}")
    
    # Method 3: Parsel for comprehensive extraction
    try:
        selector = Selector(html)
        
        # Extract emails from text
        text_content = selector.xpath('//body//text()').getall()
        full_text = ' '.join(text_content)
        
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        found_emails = re.findall(email_pattern, full_text, re.IGNORECASE)
        
        for email in found_emails:
            if validate_email_address(email):
                data["emails"].add(email.lower())
        
        # Extract phone numbers
        phone_patterns = [
            r'\+974[\s-]?\d{8}',
            r'\+974[\s-]?\d{4}[\s-]?\d{4}',
            r'974[\s-]?\d{8}',
            r'\+?\d{1,4}[\s-]?\(?\d{1,4}\)?[\s-]?\d{1,4}[\s-]?\d{1,9}',
        ]
        
        for pattern in phone_patterns:
            phones = re.findall(pattern, full_text)
            data["phones"].update(phones)
    
    except Exception as e:
        logger.warning(f"Parsel error: {e}")
    
    return data


async def crawl_website_production(base_url: str, max_pages: int = 25) -> dict:
    """
    Production-grade web crawler using httpx + parsel + scrapy logic
    """
    try:
        if not base_url.startswith(('http://', 'https://')):
            base_url = 'https://' + base_url
        
        parsed_base = urlparse(base_url)
        base_domain = parsed_base.netloc
        
        all_emails: Set[str] = set()
        all_phones: List[Dict] = []
        social_media: Dict[str, List[str]] = {
            "facebook": [], "twitter": [], "linkedin": [],
            "instagram": [], "youtube": [], "tiktok": []
        }
        
        visited_urls: Set[str] = set()
        to_visit = deque([base_url])
        pages_crawled = 0
        sitemap_found = False
        all_text = ""
        has_contact_page = False
        main_content = ""
        
        start_time = time.time()
        
        # Find sitemap
        sitemap_urls = await find_sitemap(base_url)
        if sitemap_urls:
            sitemap_found = True
            logger.info(f"Found {len(sitemap_urls)} URLs in sitemap")
            for url in sitemap_urls[:20]:
                if urlparse(url).netloc == base_domain:
                    to_visit.append(url)
        
        # Create httpx client with custom settings
        async with httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=10)
        ) as client:
            
            while to_visit and pages_crawled < max_pages and (time.time() - start_time) < 120:
                current_url = to_visit.popleft()
                
                if current_url in visited_urls:
                    continue
                
                if urlparse(current_url).netloc != base_domain:
                    continue
                
                try:
                    # Random user agent for stealth
                    headers = {
                        'User-Agent': ua.random,
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                        'Accept-Language': 'en-US,en;q=0.5',
                        'Accept-Encoding': 'gzip, deflate, br',
                        'DNT': '1',
                        'Connection': 'keep-alive',
                        'Upgrade-Insecure-Requests': '1'
                    }
                    
                    response = await client.get(current_url, headers=headers)
                    
                    if response.status_code != 200:
                        continue
                    
                    html = response.text
                    
                    # Extract data from page
                    page_data = await extract_page_data(current_url, html)
                    
                    # Collect data
                    all_emails.update(page_data["emails"])
                    all_phones.extend(page_data["phones"])
                    all_text += " " + page_data["text"]
                    
                    if page_data["is_contact_page"]:
                        has_contact_page = True
                        main_content = page_data["text"][:500]
                    
                    for platform in social_media:
                        social_media[platform].extend(page_data["social"][platform])
                    
                    visited_urls.add(current_url)
                    pages_crawled += 1
                    
                    logger.info(f"Crawled {pages_crawled}/{max_pages}: {current_url}")
                    
                    # Find new links (if not using sitemap)
                    if pages_crawled < max_pages and not sitemap_found:
                        selector = Selector(html)
                        links = selector.css('a::attr(href)').getall()
                        
                        for link in links:
                            absolute_url = urljoin(current_url, link)
                            parsed = urlparse(absolute_url)
                            
                            if (parsed.netloc == base_domain and
                                absolute_url not in visited_urls and
                                absolute_url not in to_visit):
                                
                                # Skip files
                                if not any(absolute_url.lower().endswith(ext) for ext in
                                          ['.pdf', '.jpg', '.png', '.gif', '.zip', '.doc', 
                                           '.docx', '.xlsx', '.mp4', '.mp3', '.avi']):
                                    to_visit.append(absolute_url)
                
                except httpx.TimeoutException:
                    logger.warning(f"Timeout: {current_url}")
                    continue
                except Exception as e:
                    logger.warning(f"Error crawling {current_url}: {e}")
                    continue
                
                # Small delay for politeness
                await asyncio.sleep(random.uniform(0.1, 0.3))
        
        load_time = time.time() - start_time
        
        # Clean and deduplicate social media
        for platform in social_media:
            social_media[platform] = list(set(social_media[platform]))[:5]
        
        # Parse phone numbers
        phone_list = []
        seen_phones = set()
        for phone in all_phones:
            parsed = parse_phone_number(str(phone))
            if parsed and parsed["formatted"] not in seen_phones:
                phone_list.append(parsed)
                seen_phones.add(parsed["formatted"])
        
        word_count = len(all_text.split())
        
        return {
            "url": base_url,
            "emails": list(all_emails)[:30],
            "phone_numbers": phone_list[:30],
            "social_media": social_media,
            "page_load_time": round(load_time, 2),
            "pages_crawled": pages_crawled,
            "sitemap_found": sitemap_found,
            "word_count": word_count,
            "has_contact_page": has_contact_page,
            "main_content": main_content if main_content else None
        }
    
    except Exception as e:
        logger.error(f"Crawler error: {e}")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


# ========================================
# ENDPOINTS
# ========================================

@app.get("/")
async def root():
    return {
        "message": "Instagram & Website Analyzer - PRODUCTION",
        "status": "running",
        "port": 4999,
        "version": "4.0 - POWER + SPEED + STEALTH",
        "features": {
            "instagram": "instaloader (no login)",
            "website": "httpx + parsel + scrapy logic",
            "validation": "phonenumbers + email-validator",
            "extraction": "trafilatura + selectolax",
            "stealth": "fake-useragent"
        },
        "endpoints": {
            "instagram": "POST /api/instagram",
            "website": "POST /api/website"
        }
    }

@app.post("/api/instagram", response_model=InstagramResponse)
async def analyze_instagram(request: InstagramRequest):
    """Instagram analysis using instaloader (NO LOGIN)"""
    result = get_instagram_info(request.username)
    return result

@app.post("/api/website", response_model=WebsiteResponse)
async def check_website(request: WebsiteRequest):
    """Production web crawler with all power tools"""
    result = await crawl_website_production(request.url, request.max_pages or 25)
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=4999)
