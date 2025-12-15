import time
import sys
import os
import random
import re
import requests
from bs4 import BeautifulSoup
import colorama
from colorama import Fore, Style, Back
from faker import Faker
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Initialize Colorama
colorama.init(autoreset=True)
fake = Faker()

class Utilities:
    @staticmethod
    def clear_screen():
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def print_banner():
        banner = f"""
{Fore.CYAN}{Style.BRIGHT}
 ______   ______     ______     ______    
/\\  ___\\ /\\  == \\   /\\  ___\\   /\\  ___\\   
\\ \\  __\\ \\ \\  __<   \\ \\  __\\   \\ \\  __\\   
 \\ \\_\\    \\ \\_\\ \\_\\  \\ \\_____\\  \\ \\_____\\ 
  \\/_/     \\/_/ /_/   \\/_____/   \\/_____/ 
{Fore.YELLOW}   FB ACCOUNT CREATOR   {Fore.CYAN}
 __   __     __  __     __     __     ______     ______     ______     ______    
/\\ "-.\\ \\   /\\ \\/\\ \\   /\\ \\   /\\ \\   /\\  == \\   /\\  ___\\   /\\  == \\   /\\  ___\\   
\\ \\ \\-.  \\  \\ \\ \\_\\ \\  \\ \\ \\  \\ \\ \\  \\ \\  __<   \\ \\  __\\   \\ \\  __<   \\ \\___  \\  
 \\ \\_\\\\\\"\\_\\  \\ \\_____\\  \\ \\_\\  \\ \\_\\  \\ \\_____\\  \\ \\_____\\  \\ \\_\\ \\_\\  \\/\\_____\\ 
  \\/_/ \\/_/   \\/_____/   \\/_/   \\/_/   \\/_____/   \\/_____/   \\/_/ /_/   \\/_____/ 

          (By: Antigravity & Carl John Villavito)
{Style.RESET_ALL}
"""
        print(banner)

    @staticmethod
    def log(message, type="info"):
        if type == "info":
            print(f"{Fore.CYAN}[*] {message}{Style.RESET_ALL}")
        elif type == "success":
            print(f"{Fore.GREEN}[+] {message}{Style.RESET_ALL}")
        elif type == "error":
            print(f"{Fore.RED}[!] {message}{Style.RESET_ALL}")
        elif type == "warn":
            print(f"{Fore.YELLOW}[-] {message}{Style.RESET_ALL}")
        elif type == "data":
            print(f"{Fore.MAGENTA}{message}{Style.RESET_ALL}")

class SMSScraper:
    def __init__(self):
        self.base_url = "https://receivesms.co"
        self.active_numbers_url = f"{self.base_url}/active-numbers"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    def get_active_numbers(self):
        """Scrapes the active numbers page and returns a list of number dicts."""
        Utilities.log("Scraping active numbers from receivesms.co...", "info")
        try:
            response = requests.get(self.active_numbers_url, headers=self.headers)
            if response.status_code != 200:
                Utilities.log("Failed to fetch active numbers page.", "error")
                return []

            soup = BeautifulSoup(response.text, 'html.parser')
            number_links = soup.select('div.grid > a.card.card-link')
            
            scraped_numbers = []
            for link in number_links:
                href = link.get('href')
                number_element = link.select_one('strong')
                if href and number_element:
                    number_text = number_element.get_text(strip=True)
                    full_url = self.base_url + href
                    scraped_numbers.append({
                        'number': number_text,
                        'url': full_url
                    })
            
            Utilities.log(f"Found {len(scraped_numbers)} active numbers.", "success")
            return scraped_numbers
        except Exception as e:
            Utilities.log(f"Error scraping numbers: {e}", "error")
            return []

    def wait_for_otp(self, number_url, retries=20, delay=5):
        """Polls the specific number page for a Facebook OTP code."""
        Utilities.log(f"Waiting for OTP on {number_url}...", "info")
        seen_messages = set()
        
        for i in range(retries):
            try:
                response = requests.get(number_url, headers=self.headers)
                if response.status_code != 200:
                    continue
                
                soup = BeautifulSoup(response.text, 'html.parser')
                messages_container = soup.find(id="sms-comments")
                if not messages_container:
                    continue

                articles = messages_container.find_all('article', class_='entry-card')
                
                for article in articles:
                    sms_div = article.select_one('div.sms')
                    if not sms_div: 
                        continue
                    
                    content = sms_div.get_text(" ", strip=True)
                    
                    # Check if it's a new message
                    if content in seen_messages:
                        continue
                    
                    seen_messages.add(content)
                    
                    # Look for Facebook patterns
                    # Patterns: "FB-12345", "12345 is your Facebook code"
                    match = re.search(r'(\d{5,8})', content)
                    if match and ("Facebook" in content or "FB" in content):
                        code = match.group(1)
                        Utilities.log(f"OTP Found: {code}", "success")
                        return code
                
                sys.stdout.write(f"\r{Fore.YELLOW}Waiting for OTP... ({i+1}/{retries}){Style.RESET_ALL}")
                sys.stdout.flush()
                time.sleep(delay)
                
            except Exception as e:
                Utilities.log(f"Error checking OTP: {e}", "error")
        
        return None

from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from webdriver_manager.microsoft import EdgeChromiumDriverManager

class FacebookBot:
    def __init__(self):
        self.browser_type = None
        self.binary_path = None
        
        # Options
        self.chrome_options = webdriver.ChromeOptions()
        self.chrome_options.add_argument("--headless=new") # Headless mode for stealth
        self.chrome_options.add_argument("--disable-gpu")
        self.chrome_options.add_argument("--window-size=1920,1080")
        self.chrome_options.add_argument("--disable-notifications")
        self.chrome_options.add_argument("--no-sandbox")
        self.chrome_options.add_argument("--disable-dev-shm-usage")
        self.chrome_options.add_argument("--incognito")
        self.chrome_options.add_argument("--log-level=3") # Minimal logging
        self.chrome_options.add_argument("--disable-extensions")
        self.chrome_options.add_argument("--disable-popup-blocking")
        
        self.edge_options = EdgeOptions()
        self.edge_options.add_argument("--headless=new") # Headless mode for stealth
        self.edge_options.add_argument("--disable-gpu")
        self.edge_options.add_argument("--window-size=1920,1080")
        self.edge_options.add_argument("--disable-notifications")
        self.edge_options.add_argument("--inprivate")
        self.edge_options.add_argument("--log-level=3")
        self.edge_options.add_argument("--disable-extensions")
        self.edge_options.add_argument("--disable-popup-blocking")

        self.driver = None

        # Attempt to find Browser Binary
        self.find_browser_binary()

    def find_browser_binary(self):
        # 1. Check Chrome
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
            r"C:\Chrome\chrome.exe"
        ]
        
        for path in chrome_paths:
            if os.path.exists(path):
                # Utilities.log(f"Chrome binary found at: {path}", "info")
                self.browser_type = "chrome"
                self.binary_path = path
                self.chrome_options.binary_location = path
                return

        # 2. Check Edge
        edge_paths = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            os.path.expanduser(r"~\AppData\Local\Microsoft\Edge\Application\msedge.exe")
        ]

        for path in edge_paths:
            if os.path.exists(path):
                # Utilities.log(f"Edge binary found at: {path}", "info")
                self.browser_type = "edge"
                self.binary_path = path
                self.edge_options.binary_location = path
                return

        # Utilities.log("Could not find Chrome or Edge binaries in standard locations.", "warn")

    def start_driver(self):
        Utilities.log("Launching Stealth Browser...", "info")
        try:
            if self.browser_type == "chrome":
                self.driver = webdriver.Chrome(options=self.chrome_options)
            elif self.browser_type == "edge":
                self.driver = webdriver.Edge(options=self.edge_options)
            else:
                self.driver = webdriver.Chrome(options=self.chrome_options)
        except Exception as e1:
            try:
                if self.browser_type == "chrome":
                    self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=self.chrome_options)
                elif self.browser_type == "edge":
                    self.driver = webdriver.Edge(service=EdgeService(EdgeChromiumDriverManager().install()), options=self.edge_options)
                else:
                     self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=self.chrome_options)
            except Exception as e2:
                Utilities.log(f"Browser Launch Error: {e2}", "error")
                sys.exit(1)

    def close_driver(self):
        if self.driver:
            self.driver.quit()

    def wait_for_registration_outcome(self, timeout=30):
        error_phrases = [
            "recently used to verify a different account",
            "the phone number you're trying to verify was recently used to verify a different account",
            "there was an error with your registration",
            "please try registering again",
            "we could not create your account",
            "sorry, we cannot create your account",
            "please select your pronoun",
        ]
        known_error_ids = ["reg_error_inner", "reg_error", "globalContainer"]
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                # 1. Check for Success (OTP Input)
                inputs = self.driver.find_elements(By.XPATH, "//input[contains(@name, 'code')]")
                if inputs and inputs[0].is_displayed():
                    return "success", None
                
                # 2. Check for Errors
                for eid in known_error_ids:
                    elements = self.driver.find_elements(By.ID, eid)
                    for el in elements:
                        if el.is_displayed():
                            text = el.text.lower()
                            for phrase in error_phrases:
                                if phrase.lower() in text:
                                    return "error", f"Found in #{eid}: {phrase}"
                            if "error" in text or "verify" in text:
                                return "error", f"Generic Error in #{eid}: {text}"
                
                # Check Body Text
                try:
                    body_text = self.driver.execute_script("return document.body.innerText").lower()
                    for phrase in error_phrases:
                        if phrase.lower() in body_text:
                            return "error", f"Found in Body: {phrase}"
                except:
                    pass

            except Exception:
                pass
            
            time.sleep(1)
        
        return "timeout", None
        
    def generate_identity(self):
        profile = fake.profile()
        password = fake.password(length=12, special_chars=True, digits=True, upper_case=True, lower_case=True)
        birth_date = fake.date_of_birth(minimum_age=18, maximum_age=45)
        name_parts = profile['name'].split()
        first_name = name_parts[0]
        last_name = name_parts[-1] if len(name_parts) > 1 else "Smith"
        
        return {
            "first_name": first_name,
            "last_name": last_name,
            "birth_day": str(birth_date.day),
            "birth_month": birth_date.strftime("%b"),
            "birth_month_int": str(birth_date.month),
            "birth_year": str(birth_date.year),
            "password": password,
            "gender": random.choice(["Male", "Female"])
        }

    def create_account(self, number_data):
        identity = self.generate_identity()
        scraped_number = number_data['number']
        
        Utilities.log("------------------------------------------------", "data")
        Utilities.log(f"Attempting to create account for: {identity['first_name']} {identity['last_name']}", "info")
        Utilities.log(f"Using Number: {scraped_number}", "info")
        
        try:
            self.driver.get("https://www.facebook.com/r.php?entry_point=login")
            
            # Form Filling
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.NAME, "firstname")))
            
            Utilities.log(f"Entered Firstname: {identity['first_name']}", "data")
            self.driver.find_element(By.NAME, "firstname").send_keys(identity['first_name'])
            
            Utilities.log(f"Entered Lastname: {identity['last_name']}", "data")
            self.driver.find_element(By.NAME, "lastname").send_keys(identity['last_name'])
            
            clean_number = scraped_number.replace(" ", "").replace("-", "")
            Utilities.log(f"Entered Number: {clean_number}", "data")
            self.driver.find_element(By.NAME, "reg_email__").send_keys(clean_number)
            
            Utilities.log(f"Entered Password: {identity['password']}", "data")
            self.driver.find_element(By.NAME, "reg_passwd__").send_keys(identity['password'])
            
            Utilities.log(f"Selected Birth Year: {identity['birth_year']}", "data")
            self.driver.find_element(By.ID, "year").send_keys(identity['birth_year'])
            
            Utilities.log(f"Selected Birth Month: {identity['birth_month']}", "data")
            self.driver.find_element(By.ID, "month").send_keys(identity['birth_month'])
            
            Utilities.log(f"Selected Birth Day: {identity['birth_day']}", "data")
            self.driver.find_element(By.ID, "day").send_keys(identity['birth_day'])
            
            try:
                Utilities.log(f"Selected Gender: {identity['gender']}", "data")
                if identity['gender'] == "Female":
                    self.driver.find_element(By.XPATH, "//input[@name='sex' and @value='1']").click()
                elif identity['gender'] == "Male":
                    self.driver.find_element(By.XPATH, "//input[@name='sex' and @value='2']").click()
            except:
                pass

            time.sleep(1)
            Utilities.log("Clicking Submit Button...", "data")
            self.driver.find_element(By.NAME, "websubmit").click()
            
            Utilities.log("Submitted Registration Form. Validating...", "info")
            
            outcome, message = self.wait_for_registration_outcome()
            
            if outcome == "error":
                Utilities.log(f"Registration Failed: {message}", "warn")
                return False
            elif outcome == "timeout":
                Utilities.log("Timed out waiting for registration response.", "error")
                return False
            elif outcome == "success":
                Utilities.log("Successfully redirected to OTP entry page.", "success")
            
            # Try to get OTP
            scraper = SMSScraper()
            otp = scraper.wait_for_otp(number_data['url'])
            
            if otp:
                Utilities.log(f"Entering OTP: {otp}", "info")
                try:
                    code_input = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, "//input[contains(@name, 'code')]"))
                    )
                    code_input.send_keys(otp)
                    code_input.send_keys(Keys.ENTER)
                    
                    time.sleep(5)
                    cookies = self.driver.get_cookies()
                    cookie_hs = "; ".join([f"{c['name']}={c['value']}" for c in cookies])
                    uid = next((c['value'] for c in cookies if c['name'] == 'c_user'), "Unknown")
                    
                    Utilities.log("Account Creation Process Completed!", "success")
                    
                    details = f"{identity['first_name']} {identity['last_name']}|{uid}|{identity['password']}|{cookie_hs}\n"
                    with open("accounts.txt", "a") as f:
                        f.write(details)
                    print(f"{Fore.GREEN}[+] SAVED: {details.strip()}{Style.RESET_ALL}")

                    return True

                except TimeoutException:
                    Utilities.log("Could not interact with OTP input field.", "error")
                    return False
            else:
                Utilities.log("OTP not received in time.", "error")
                return False

        except Exception as e:
            Utilities.log(f"An error occurred during account creation: {e}", "error")
            return False

def main():
    Utilities.clear_screen()
    Utilities.print_banner()
    
    try:
        limit = int(input(f"{Fore.YELLOW}Enter Account Goal (e.g., 100): {Style.RESET_ALL}"))
    except ValueError:
        limit = 1
        
    scraper = SMSScraper()
    numbers = scraper.get_active_numbers()
    
    if not numbers:
        Utilities.log("No numbers found. Exiting.", "error")
        return

    bot = FacebookBot()
    bot.start_driver()
    
    count = 0
    num_index = 0
    
    try:
        while count < limit:
            if num_index >= len(numbers):
                Utilities.log("Ran out of numbers. Refreshing list...", "warn")
                numbers = scraper.get_active_numbers()
                num_index = 0
                if not numbers:
                    break
            
            current_number = numbers[num_index]
            success = bot.create_account(current_number)
            
            if success:
                count += 1
                Utilities.log("Waiting 10 seconds before next account...", "info")
                time.sleep(10)
            else:
                Utilities.log("Failed. Trying next number...", "warn")
                bot.driver.delete_all_cookies()
            
            num_index += 1
            
    except KeyboardInterrupt:
        print("\nStopping...")
        
    finally:
        bot.close_driver()
        Utilities.log("Done.", "info")

if __name__ == "__main__":
    main()
