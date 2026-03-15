import os
import random
import string
import requests
import time
from datetime import datetime
from collections import deque
import threading

class SimpleLightshot:
    def __init__(self, save_folder="images", use_proxy=True):
        """Initialize the downloader with anti-ban protection"""
        self.save_folder = save_folder
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        os.makedirs(save_folder, exist_ok=True)  # Create folder if it doesn't exist
        
        self.downloaded = 0  # Counter for successfully downloaded images
        self.attempts = 0    # Total attempts counter
        
        # Anti-ban protection settings
        self.use_proxy = use_proxy
        self.proxy_list = self.load_proxies()  # Load proxy list
        self.current_proxy = None
        self.request_times = deque(maxlen=10)  # Track last 10 request times for rate limiting
        
        # Statistics and timing
        self.start_time = None
        self.last_request_time = 0
        self.min_delay = 1.0   # Minimum delay between requests in seconds
        self.max_delay = 3.0    # Maximum delay between requests in seconds
        
    def load_proxies(self):
        """Load free proxy list to avoid IP bans"""
        # Start with None (direct connection) as fallback
        proxies = [None]
        
        # Try to fetch fresh proxies from free proxy API
        try:
            print("📡 Fetching fresh proxies...")
            response = requests.get(
                "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all", 
                timeout=5
            )
            if response.status_code == 200:
                proxy_list = response.text.strip().split('\r\n')
                for proxy in proxy_list[:20]:  # Take first 20 proxies
                    proxies.append(f"http://{proxy}")
                print(f"✅ Loaded {len(proxies)-1} proxies")
        except Exception as e:
            print(f"⚠️ Could not fetch proxies: {e}")
            print("   Will continue without proxies")
            
        return proxies
    
    def get_proxy(self):
        """Get a random proxy from the list"""
        if not self.use_proxy or not self.proxy_list:
            return None
        return random.choice(self.proxy_list)
    
    def rotate_proxy(self):
        """Change proxy to avoid IP bans"""
        self.current_proxy = self.get_proxy()
        if self.current_proxy:
            self.session.proxies = {
                'http': self.current_proxy,
                'https': self.current_proxy
            }
            print(f"🔄 Switched proxy to: {self.current_proxy}")
        else:
            self.session.proxies = {}
            print("🔄 Switched to direct connection")
    
    def check_rate_limit(self):
        """Check and adjust request frequency to avoid rate limiting"""
        now = time.time()
        
        # Add current request time to the deque
        self.request_times.append(now)
        
        # If we have enough requests to check rate
        if len(self.request_times) == self.request_times.maxlen:
            time_span = now - self.request_times[0]
            if time_span < 5:  # Less than 5 seconds for 10 requests
                delay = random.uniform(2, 4)
                print(f"⏳ Too many requests, pausing for {delay:.1f}s...")
                time.sleep(delay)
        
        # Basic delay between requests
        if self.last_request_time > 0:
            elapsed = now - self.last_request_time
            if elapsed < self.min_delay:
                time.sleep(self.min_delay - elapsed)
        
        self.last_request_time = time.time()
    
    def generate_code(self):
        """Generate random 6-character Lightshot code"""
        return ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
    
    def download(self, code):
        """Try to download image with anti-ban protection"""
        
        # Check rate limit before making request
        self.check_rate_limit()
        
        # Randomly rotate proxy (about 1 in 20 requests)
        if random.random() < 0.05:
            self.rotate_proxy()
        
        # Rotate User-Agent to look like different browsers
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/537.36',
        ]
        self.session.headers.update({'User-Agent': random.choice(user_agents)})
        
        # Try different URL formats
        urls = [
            f"https://image.prntscr.com/image/{code}.png",
            f"https://i.imgur.com/{code}.png",
            f"https://prnt.sc/{code}"
        ]
        
        for url in urls:
            try:
                # Random delay before each request (0.5-1.5 seconds)
                time.sleep(random.uniform(0.5, 1.5))
                
                print(f"   Trying: {url}")
                r = self.session.get(url, timeout=10)
                
                if r.status_code == 200:
                    if 'image' in r.headers.get('content-type', ''):
                        # Save the image
                        name = f"{code}_{int(time.time())}.png"
                        path = os.path.join(self.save_folder, name)
                        with open(path, 'wb') as f:
                            f.write(r.content)
                        return True
                    elif r.status_code == 429:  # Too Many Requests
                        print("⚠️ Rate limit detected, switching proxy...")
                        self.rotate_proxy()
                        time.sleep(5)
                elif r.status_code == 403:  # Forbidden
                    print("⚠️ Access forbidden, switching proxy...")
                    self.rotate_proxy()
                    time.sleep(3)
                    
            except requests.exceptions.ProxyError:
                print("⚠️ Proxy error, switching...")
                self.rotate_proxy()
            except requests.exceptions.ConnectionError:
                print("⚠️ Connection error, pausing...")
                time.sleep(3)
            except Exception as e:
                print(f"⚠️ Unexpected error: {e}")
                continue
                
        return False
    
    def run(self):
        """Main execution loop with infinite attempts"""
        print("=" * 60)
        print("SIMPLE LIGHTSHOT DOWNLOADER (Anti-Ban Edition)")
        print("=" * 60)
        
        # Ask user how many images to download
        while True:
            try:
                target = int(input("How many images to download? (default 50): ") or "50")
                if target > 0:
                    break
                else:
                    print("Please enter a positive number")
            except ValueError:
                print("Please enter a valid number")
        
        print(f"\n🎯 Target: {target} images")
        print("🛡️ Anti-ban protection: ACTIVE")
        print("🔄 Proxy rotation: ENABLED")
        print("⏱️  Dynamic delays: ACTIVE")
        print("Press Ctrl+C to stop\n")
        
        self.start_time = datetime.now()
        
        try:
            # Continue until we reach target (infinite attempts)
            while self.downloaded < target:
                self.attempts += 1
                code = self.generate_code()
                
                # Calculate and display progress
                elapsed = (datetime.now() - self.start_time).total_seconds()
                rate = self.downloaded / max(1, elapsed) * 60  # Images per minute
                
                print(f"\n📸 Attempt #{self.attempts} | Code: {code}")
                print(f"   Downloaded: {self.downloaded}/{target} | Rate: {rate:.1f}/min")
                
                if self.download(code):
                    self.downloaded += 1
                    print(f"   ✅ SUCCESS! Total: {self.downloaded}/{target}")
                else:
                    print(f"   ❌ Failed")
                
                # Dynamic delay based on success rate
                if self.downloaded > 0 and self.attempts > 10:
                    success_rate = self.downloaded / self.attempts
                    if success_rate < 0.05:  # Less than 5% success rate
                        delay = random.uniform(2, 4)
                        print(f"   ⏳ Low success rate ({success_rate:.1%}), extra delay: {delay:.1f}s")
                        time.sleep(delay)
            
            # Show final statistics when target reached
            self.show_final_stats(target)
            
        except KeyboardInterrupt:
            # Show statistics if user interrupts
            self.show_final_stats(target, interrupted=True)
    
    def show_final_stats(self, target, interrupted=False):
        """Display final statistics"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        
        print("\n" + "=" * 60)
        if interrupted:
            print("⚠️ STOPPED BY USER")
        else:
            print("✅ COMPLETE!")
        print("=" * 60)
        
        print(f"📊 STATISTICS:")
        print(f"   Target: {target} images")
        print(f"   Downloaded: {self.downloaded} images")
        print(f"   Attempts: {self.attempts}")
        
        if self.attempts > 0:
            success_rate = (self.downloaded / self.attempts) * 100
            print(f"   Success rate: {success_rate:.2f}%")
        
        if elapsed > 0:
            rate = self.downloaded / elapsed * 60
            print(f"   Average rate: {rate:.1f} images/minute")
        
        print(f"   Time elapsed: {elapsed:.0f} seconds")
        print(f"   Saved to: {os.path.abspath(self.save_folder)}")
        print("=" * 60)

def main():
    """Main function to start the downloader"""
    print("Loading anti-ban protection...")
    
    # Create downloader instance
    downloader = SimpleLightshot("downloaded_images", use_proxy=True)
    
    # Start downloading
    downloader.run()

if __name__ == "__main__":
    main()