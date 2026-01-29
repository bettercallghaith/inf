"""
Test script for the Instagram & Website Analyzer API
Run this from the project root directory
"""
import requests
import json

BASE_URL = "http://localhost:4999"

def test_instagram(username: str):
    """Test Instagram analysis endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing Instagram Analysis for: @{username}")
    print('='*60)
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/instagram",
            json={"username": username},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success!\n")
            print(f"Username: @{data['username']}")
            print(f"Followers: {data['followers']:,}")
            print(f"Following: {data['following']:,}")
            print(f"Posts: {data['posts_count']:,}")
            print(f"Engagement Rate: {data['engagement_rate']}%")
            print(f"Last Posted: {data['last_posted_date']}")
            print(f"Verified: {'✓' if data['is_verified'] else '✗'}")
            print(f"Private: {'✓' if data['is_private'] else '✗'}")
            if data['biography']:
                print(f"Bio: {data['biography'][:100]}...")
        else:
            print(f"\n❌ Error {response.status_code}")
            print(response.json())
    
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Error: Cannot connect to {BASE_URL}")
        print("Make sure the API server is running on port 4999")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


def test_website(url: str):
    """Test website analysis endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing Website Analysis for: {url}")
    print('='*60)
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/website",
            json={"url": url},
            timeout=40
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ Success!\n")
            print(f"URL: {data['url']}")
            print(f"Load Time: {data['page_load_time']}s")
            print(f"Quality Score: {data['content_quality_score']}/100")
            print(f"Word Count: {data['word_count']:,}")
            print(f"\nContact Information:")
            print(f"  Has +974 Numbers: {'✓' if data['has_974_number'] else '✗'}")
            if data['phone_numbers_974']:
                print(f"  Qatar Numbers Found: {', '.join(data['phone_numbers_974'][:5])}")
            if data['emails']:
                print(f"  Emails Found: {', '.join(data['emails'][:5])}")
            print(f"  Has Contact Info: {'✓' if data['has_contact_info'] else '✗'}")
        else:
            print(f"\n❌ Error {response.status_code}")
            print(response.json())
    
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Error: Cannot connect to {BASE_URL}")
        print("Make sure the API server is running on port 4999")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Instagram & Website Analyzer - Test Suite")
    print("="*60)
    print(f"\nTesting API at: {BASE_URL}")
    print("\nMake sure the API server is running:")
    print("  cd app && python main.py")
    print("\nOr:")
    print("  uvicorn app.main:app --reload --host 0.0.0.0 --port 4999")
    
    # Test Instagram
    test_instagram("cristiano")
    
    # Test Website
    test_website("https://www.notjustanalytics.com")
    
    print("\n" + "="*60)
    print("Tests Completed!")
    print("="*60 + "\n")
