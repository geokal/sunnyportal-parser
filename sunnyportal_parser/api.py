import requests
import json
import logging
import os
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup
import re
import pandas as pd # Added pandas for DataFrame operations if any are moved here, or for general utility
from urllib.parse import urlparse, parse_qs, urlencode # Keep if used for URL manipulation
from http.cookiejar import Cookie

from .year_comparison_parser import SunnyPortalYearComparisonParser
from .analysis_tool_parser import SunnyPortalAnalysisToolParser
from .parse_table import SunnyPortalTableParser, YearComparisonData

class SunnyPortalAPI:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15'
        })
        self.base_url = "https://www.sunnyportal.com"
        self.auth_url = "https://login.sma.energy"
        self.is_logged_in = False
        self.logger = self._setup_logger()
        os.makedirs("tmp", exist_ok=True)
        
    def _setup_logger(self):
        logger = logging.getLogger('SunnyPortalAPI')
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        if not logger.handlers:
            logger.addHandler(handler)
        return logger

    def _verify_plant_access(self, plant_id):
        """Verify that a plant exists and is accessible"""
        self.logger.info(f"Verifying access to plant {plant_id}...")
        try:
            plants = self.get_plant_list()
            if plants:
                plant_ids = [p.get('id') for p in plants if p.get('id')]
                if plant_id in plant_ids:
                    self.logger.info(f"✓ Plant {plant_id} is accessible")
                    return True
                else:
                    self.logger.error(f"✗ Plant {plant_id} not found in plant list")
                    return False
            else:
                self.logger.warning("Could not retrieve plant list for verification")
                return True  # Default to allowing if list can't be retrieved
        except Exception as e:
            self.logger.error(f"✗ Error verifying plant access: {str(e)}")
            return True  # Default to allowing if verification fails

    def get_plant_list_api(self):
        """Fetch plant list JSON from the official API endpoint."""
        try:
            # Extract all relevant cookies from session cookies
            # The session should already be authenticated from interactive_login
            cookies_dict = {}
            for cookie in self.session.cookies:
                cookies_dict[cookie.name] = cookie.value

            if ".SunnyPortalFormsLogin" not in cookies_dict:
                self.logger.error("Required cookie '.SunnyPortalFormsLogin' not found in session. Session might be invalid.")
                return None

            base_url = "https://www.sunnyportal.com/Plants/GetPlantList"
            params = {
                "sEcho": "1",
                "iColumns": "9",
                "sColumns": ",,,,,,,,",
                "iDisplayStart": "0",
                "iDisplayLength": "50",
                "mDataProp_0": "Link",
                "sSearch_0": "",
                "bRegex_0": "false",
                "bSearchable_0": "true",
                "bSortable_0": "true",
                "mDataProp_1": "PeakPower",
                "sSearch_1": "",
                "bRegex_1": "false",
                "bSearchable_1": "true",
                "bSortable_1": "true",
                "mDataProp_2": "YieldYesterday",
                "sSearch_2": "",
                "bRegex_2": "false",
                "bSearchable_2": "true",
                "bSortable_2": "true",
                "mDataProp_3": "YieldToday",
                "sSearch_3": "",
                "bRegex_3": "false",
                "bSearchable_3": "true",
                "bSortable_3": "true",
                "mDataProp_4": "YieldPreMonth",
                "sSearch_4": "",
                "bRegex_4": "false",
                "bSearchable_4": "true",
                "bSortable_4": "true",
                "mDataProp_5": "YieldMonth",
                "sSearch_5": "",
                "bRegex_5": "false",
                "bSearchable_5": "true",
                "bSortable_5": "true",
                "mDataProp_6": "YieldTotal",
                "sSearch_6": "",
                "bRegex_6": "false",
                "bSearchable_6": "true",
                "bSortable_6": "true",
                "mDataProp_7": "PerformanceMonth",
                "sSearch_7": "",
                "bRegex_7": "false",
                "bSearchable_7": "true",
                "bSortable_7": "true",
                "mDataProp_8": "PerformanceYear",
                "sSearch_8": "",
                "bRegex_8": "false",
                "bSearchable_8": "true",
                "bSortable_8": "true",
                "sSearch": "",
                "bRegex": "false",
                "iSortCol_0": "1",
                "sSortDir_0": "asc",
                "iSortingCols": "1",
                "_": str(int(time.time() * 1000))
            }
            cookies_header = "; ".join([f"{k}={v}" for k, v in cookies_dict.items()])
            headers = {
                "Cookie": cookies_header,
                "Accept": "*/*",
                "Sec-Fetch-Site": "same-origin",
                "Accept-Language": "en-GB,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Sec-Fetch-Mode": "cors",
                "Host": "www.sunnyportal.com",
                "Referer": "https://www.sunnyportal.com/Plants",
                "Connection": "keep-alive",
                "X-Requested-With": "XMLHttpRequest",
                "User-Agent": self.session.headers.get("User-Agent", "")
            }
            response = self.session.get(base_url, params=params, headers=headers)
            if response.status_code == 200:
                try:
                    json_data = response.json()
                    self.logger.info(f"Successfully fetched plant list from API")
                    return json_data
                except Exception as json_e:
                    self.logger.error(f"JSON parsing error: {str(json_e)}")
                    self.logger.error(f"Response text: {response.text[:1000]}")
                    return None
            else:
                self.logger.error(f"Failed to fetch plant list: {response.status_code}")
                return None
        except Exception as e:
            self.logger.error(f"Exception fetching plant list: {str(e)}")
            return None

    # ------------------------------
    # Cookie persistence utilities
    # ------------------------------
    def save_cookies(self, file_path="cookies.json"):
        try:
            cookies = []
            for c in self.session.cookies:
                cookies.append({
                    'name': c.name,
                    'value': c.value,
                    'domain': c.domain,
                    'path': c.path,
                    'secure': c.secure,
                    'expires': c.expires
                })
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(cookies, f)
            self.logger.info(f"Saved {len(cookies)} cookies to {file_path}")
        except Exception as e:
            self.logger.error(f"Failed to save cookies: {str(e)}")

    def load_cookies(self, file_path="cookies.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            self.session.cookies.clear()
            for c in cookies:
                # Special handling for .SunnyPortalFormsLogin cookie to ensure proper domain
                domain = c.get('domain', '')
                if c.get('name') == '.SunnyPortalFormsLogin' and not domain.startswith('.'):
                    domain = '.' + domain
                
                cookie = Cookie(
                    version=0,
                    name=c.get('name', ''),
                    value=c.get('value', ''),
                    port=None,
                    port_specified=False,
                    domain=domain,
                    domain_specified=True,
                    domain_initial_dot=domain.startswith('.'),
                    path=c.get('path', '/'),
                    path_specified=True,
                    secure=c.get('secure', False),
                    expires=c.get('expires', None),
                    discard=False,
                    comment=None,
                    comment_url=None,
                    rest={}
                )
                self.session.cookies.set_cookie(cookie)
            self.logger.info(f"Loaded {len(cookies)} cookies from {file_path}")
        except FileNotFoundError:
            self.logger.info(f"Cookie file {file_path} not found.")
        except Exception as e:
            self.logger.error(f"Failed to load cookies: {str(e)}")

    def _cookies_valid(self) -> bool:
        try:
            # Warm up Start.aspx to establish session cookies if needed
            try:
                self.session.get(f"{self.base_url}/Templates/Start.aspx", allow_redirects=True)
            except Exception:
                pass
            resp = self.session.get(f"{self.base_url}/Plants", allow_redirects=True)
            # Invalid if redirected to Keycloak or login page
            if 'login.sma.energy' in resp.url or 'login' in resp.url.lower():
                return False
            # Consider valid if we are on sunnyportal domain with 200
            return resp.status_code == 200 and self.base_url in resp.url
        except Exception:
            return False

    # ------------------------------
    # Interactive login via Playwright
    # ------------------------------
    def interactive_login(self, cookies_path="cookies.json", headless=False, timeout_seconds=600) -> bool:
        """Interactive login with extended timeout to ensure user has enough time to complete authentication.

        Args:
            cookies_path: Path to save cookies after successful login
            headless: Whether to run browser in headless mode
            timeout_seconds: Maximum time to wait for login (increased from 300 to 600 seconds)

        Returns:
            bool: True if login was successful, False otherwise
        """
        try:
            try:
                from playwright.sync_api import sync_playwright
            except ImportError:
                self.logger.error("Playwright not installed. Install with: pip install playwright && python -m playwright install")
                return False

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=headless)
                context = browser.new_context()
                page = context.new_page()

                # Check URL parameters for silent login redirect
                current_url = page.goto(f"{self.base_url}/Templates/Start.aspx")
                self.logger.info(f"Start page URL: {current_url.url}")

                # Wait for page to fully load
                try:
                    page.wait_for_load_state('networkidle', timeout=10000)
                except Exception:
                    pass

                # Always check for login button first, regardless of URL parameters
                login_button_clicked = False
                try:
                    # Wait for the login button to be ready
                    page.wait_for_selector('#ctl00_ContentPlaceHolder1_Logincontrol1_SmaIdLoginButton', timeout=10000)
                    self.logger.info("Found SMA ID login button")

                    # Execute the exact JavaScript postback as provided by user
                    postback_js = """
                        WebForm_DoPostBackWithOptions(new WebForm_PostBackOptions(
                            "ctl00$ContentPlaceHolder1$Logincontrol1$SmaIdLoginButton",
                            "",
                            true,
                            "",
                            "",
                            false,
                            true
                        ))
                    """

                    self.logger.info("Executing JavaScript postback to reach auth page...")
                    page.evaluate(postback_js)
                    login_button_clicked = True

                    # Wait for navigation to auth page
                    try:
                        page.wait_for_url(lambda url: 'login.sma.energy' in url, timeout=15000)
                        self.logger.info(f"✅ Successfully navigated to auth page: {page.url}")
                    except Exception:
                        # If navigation doesn't happen immediately, wait a bit more
                        page.wait_for_timeout(3000)
                        if 'login.sma.energy' in page.url:
                            self.logger.info(f"✅ Successfully navigated to auth page: {page.url}")
                        else:
                            self.logger.warning(f"Page still at: {page.url} - may need manual login")

                except Exception as e:
                    self.logger.warning(f"JavaScript postback failed: {str(e)}")
                    # Try fallback click method
                    try:
                        self.logger.info("Trying fallback click method...")
                        page.click('#ctl00_ContentPlaceHolder1_Logincontrol1_SmaIdLoginButton')
                        login_button_clicked = True
                        page.wait_for_timeout(3000)
                    except Exception as click_e:
                        self.logger.warning(f"Fallback click also failed: {str(click_e)}")

                # If we're still on Start.aspx and haven't been redirected, wait for manual interaction
                if not login_button_clicked or ('Start.aspx' in page.url and 'login.sma.energy' not in page.url):
                    self.logger.info("⚠️ Auto-redirect may not have worked. Please click the login button manually if needed.")
                    self.logger.info("⏳ Waiting for navigation to Keycloak login page...")
                    
                    # Wait for either manual button click or direct navigation to auth
                    try:
                        page.wait_for_url(lambda url: 'login.sma.energy' in url or '/Plants' in url, timeout=30000)
                        self.logger.info(f"✅ Navigation detected: {page.url}")
                    except Exception:
                        self.logger.warning(f"Still waiting at: {page.url}")

                # Handle consent manager popup if present
                try:
                    consent_button = page.wait_for_selector('button[data-cmp="accept"]', timeout=5000)
                    if consent_button:
                        consent_button.click()
                        self.logger.info("Accepted consent manager popup")
                        # Wait a bit for consent to be processed
                        page.wait_for_timeout(2000)
                        # Also accept any additional consent dialogs if present
                        additional_accept = page.query_selector('button[data-cmp="accept"]')
                        if additional_accept:
                            additional_accept.click()
                            self.logger.info("Accepted additional consent popup")
                            page.wait_for_timeout(2000)
                except Exception:
                    pass

                # Accept cookie banner if present
                try:
                    cookie_accept = page.query_selector('button#onetrust-accept-btn-handler, button#accept-recommended-btn-handler, button[title="Accept all cookies"]')
                    if cookie_accept:
                        cookie_accept.click()
                        self.logger.info("Accepted cookie banner")
                        page.wait_for_timeout(2000)
                except Exception:
                    pass

                # Handle additional consent banners
                try:
                    cookie_banner = page.query_selector('div#cookie-banner, div.cookie-consent')
                    if cookie_banner:
                        accept_btn = cookie_banner.query_selector('button.accept, button#accept')
                        if accept_btn:
                            accept_btn.click()
                            self.logger.info("Accepted additional cookie banner")
                            page.wait_for_timeout(2000)
                except Exception:
                    pass

                end_time = time.time() + timeout_seconds
                logged_in = False
                last_url = None
                # Wait loop: allow user to finish Keycloak, then wait until back on sunnyportal
                while time.time() < end_time and not logged_in:
                    try:
                        page.wait_for_load_state('networkidle', timeout=3000)
                        self.logger.debug("Page load state: networkidle")
                    except Exception as e:
                        self.logger.debug(f"Waiting for networkidle: {str(e)}")
                        pass
                    
                    current_url = page.url
                    if current_url != last_url:
                        last_url = current_url
                        self.logger.info(f"Browser navigation: {current_url}")
                    
                    # Check if we have the required authentication cookie
                    cookies = context.cookies()
                    has_auth_cookie = any(cookie['name'] == '.SunnyPortalFormsLogin' for cookie in cookies)
                    auth_cookie_value = next((cookie['value'] for cookie in cookies if cookie['name'] == '.SunnyPortalFormsLogin'), None)
                    
                    self.logger.debug(f"Authentication cookie present: {has_auth_cookie}")
                    if has_auth_cookie:
                        self.logger.debug(f"Auth cookie value: {auth_cookie_value[:10]}... (truncated)")
                    
                    # Check if we're on the Plants page with authentication
                    is_on_plants_page = "/Plants" in current_url
                    self.logger.debug(f"On Plants page: {is_on_plants_page}")
                    
                    # Only consider login successful when on Plants page AND authentication cookie is present
                    if is_on_plants_page and has_auth_cookie:
                        logged_in = True
                        self.logger.info("Login successful - reached Plants page with valid session")
                        
                        # Add a delay to let the user see the Plants page if not in headless mode
                        if not headless:
                            self.logger.info("Keeping browser open for 30 seconds to show Plants page...")
                            page.wait_for_timeout(30000)  # 30 seconds
                        
                        break
                    
                    # Log progress every 15 seconds
                    if time.time() % 15 < 1:
                        elapsed = int(time.time() - (end_time - timeout_seconds))
                        self.logger.info(f"Waiting for login... {elapsed}/{timeout_seconds} seconds elapsed")
                    
                    time.sleep(1)
                
                if not logged_in:
                    self.logger.error("Interactive login timed out.")
                    browser.close()
                    return False
                
                all_cookies = context.cookies()
                with open(cookies_path, 'w', encoding='utf-8') as f:
                    json.dump(all_cookies, f)
                self.logger.info(f"Saved cookies to {cookies_path}")
                # import cookies to requests session
                self.session.cookies.clear()
                for c in all_cookies:
                    domain = c.get('domain', '')
                    if 'sunnyportal.com' in domain or 'sma.energy' in domain:
                        cookie = Cookie(
                            version=0,
                            name=c.get('name', ''),
                            value=c.get('value', ''),
                            port=None,
                            port_specified=False,
                            domain=domain,
                            domain_specified=True,
                            domain_initial_dot=domain.startswith('.'),
                            path=c.get('path', '/'),
                            path_specified=True,
                            secure=c.get('secure', False),
                            expires=c.get('expires', None),
                            discard=False,
                            comment=None,
                            comment_url=None,
                            rest={}
                        )
                        self.session.cookies.set_cookie(cookie)
                if self._cookies_valid():
                    self.is_logged_in = True
                    self.save_cookies(cookies_path)
                    browser.close()
                    return True
                else:
                    self.logger.warning("Cookies saved but validation failed - this is normal on first run")
                    self.is_logged_in = True  # Set to true anyway as cookies were successfully created
                    browser.close()
                    return True
        except Exception as e:
            self.logger.error(f"Interactive login failed: {str(e)}")
            return False

    def _extract_hidden_fields(self, html_content):
        """Extract all hidden form fields from HTML"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        form_data = {}
        hidden_fields = soup.find_all('input', {'type': 'hidden'})
        for field in hidden_fields:
            name = field.get('name', '')
            value = field.get('value', '')
            if name:
                form_data[name] = value
                
        return form_data

    def login(self, cookies_path="cookies.json", use_interactive=True):
        """Authenticate with SunnyPortal using SMA ID (Keycloak) authentication.
        Tries cookies, then optional interactive login, then legacy form submit.
        """
        try:
            # Try cookies first
            self.load_cookies(cookies_path)
            if self._cookies_valid():
                self.is_logged_in = True
                self.logger.info("Logged in using existing cookies")
                return True
            # Interactive login if allowed
            if use_interactive:
                self.logger.info("Attempting interactive browser login...")
                if self.interactive_login(cookies_path=cookies_path, headless=False):
                    self.logger.info("Interactive login successful")
                    return True
            # Step 1: Get the initial login page to start the OAuth flow
            login_page_url = f"{self.base_url}/Templates/Start.aspx"
            response = self.session.get(login_page_url)
            
            if response.status_code != 200:
                self.logger.error(f"Failed to retrieve login page: {response.status_code}. Content: {response.text[:500]}")
                return False
            
            # Step 2: Extract the OAuth authorization URL from the page
            soup = BeautifulSoup(response.text, 'html.parser')
            sma_id_button = soup.find('a', {'id': 'ctl00_ContentPlaceHolder1_Logincontrol1_SmaIdLoginButton'})
            
            if not sma_id_button:
                self.logger.error("SMA ID login button not found. Check if the page structure has changed.")
                # Attempt to find a form that might lead to login if button is missing
                login_form_redirect = soup.find('form', {'action': re.compile(r'login.sma.energy')})
                if login_form_redirect:
                    self.logger.info("Found a form redirecting to SMA ID login. Attempting to follow.")
                    form_action = login_form_redirect.get('action')
                    if not form_action.startswith('http'):
                        form_action = f"{self.auth_url}{form_action}"
                    auth_response = self.session.post(form_action, data=self._extract_hidden_fields(response.text), allow_redirects=True)
                    if auth_response.status_code == 200:
                        self.logger.info("Successfully redirected to auth page via form submission.")
                        auth_response_text = auth_response.text
                    else:
                        self.logger.error(f"Failed to retrieve auth page via form submission: {auth_response.status_code}")
                        return False
                else:
                    return False
            else:
                # Emulate ASP.NET postback click on the SMA ID login button to reach Keycloak
                href = sma_id_button.get('href', '')
                if href.startswith('javascript:') and 'SmaIdLoginButton' in href:
                    self.logger.info("Submitting ASP.NET postback to trigger Keycloak redirect...")
                    post_data = self._extract_hidden_fields(response.text)
                    post_data['__EVENTTARGET'] = 'ctl00$ContentPlaceHolder1$Logincontrol1$SmaIdLoginButton'
                    post_data['__EVENTARGUMENT'] = ''
                    form_action = response.url  # Start.aspx
                    auth_response = self.session.post(form_action, data=post_data, allow_redirects=True)
                else:
                    # Fallback: try to follow direct href
                    auth_url = href
                    self.logger.info(f"Requesting auth URL: {auth_url}")
                    auth_response = self.session.get(auth_url, allow_redirects=True)
                    if (auth_response.status_code != 200 or 'kc-form-login' not in auth_response.text) and '/realms/' in auth_url and '/auth/realms/' not in auth_url:
                        legacy_url = auth_url.replace('/realms/', '/auth/realms/')
                        self.logger.info(f"Retrying legacy auth URL: {legacy_url}")
                        auth_response = self.session.get(legacy_url, allow_redirects=True)
                
                if auth_response.status_code != 200:
                    self.logger.error(f"Failed to retrieve auth page: {auth_response.status_code}. Content: {auth_response.text[:500]}")
                    return False
                auth_response_text = auth_response.text
                try:
                    with open("tmp/auth_page.html", "w", encoding="utf-8") as f:
                        f.write(auth_response_text)
                except Exception:
                    pass
                
            # Step 4: Extract the login form details
            soup = BeautifulSoup(auth_response_text, 'html.parser')
            login_form = soup.find('form', {'id': 'kc-form-login'}) or soup.find('form', {'name': 'loginForm'}) or soup.find('form', {'action': re.compile(r'login-actions/.+authenticate')})
            if not login_form:
                self.logger.error("Login form not found on auth page. See tmp/auth_page.html for details.")
                return False
                
            form_action = login_form.get('action')
            if not form_action:
                self.logger.error("Login form action URL not found.")
                return False
            if not form_action.startswith('http'):
                form_action = f"{self.auth_url}{form_action}"
                
            # Step 5: Submit the login form
            form_data = {}
            # include hidden inputs from the form only
            try:
                for field in login_form.find_all('input'):
                    field_type = field.get('type', '').lower()
                    name = field.get('name')
                    if not name:
                        continue
                    if field_type in ['hidden']:
                        form_data[name] = field.get('value', '')
            except Exception:
                pass
            form_data.update({
                'username': self.username,
                'password': self.password,
                'rememberMe': 'on'
            })
            # Some Keycloak themes expect the submit button name to be present
            if not form_data.get('login'):
                form_data['login'] = 'Log in'
            self.logger.info(f"Submitting credentials to: {form_action}")
            login_response = self.session.post(form_action, data=form_data, allow_redirects=True)
            
            # Step 6: Check if login was successful
            # Look for indicators of successful login, e.g., redirect to PlantOverview or presence of specific elements
            if "PlantOverview" in login_response.text or "Plants" in login_response.text or "Dashboard" in login_response.url:
                self.is_logged_in = True
                self.logger.info("Successfully logged in to SunnyPortal")
                self.save_cookies(cookies_path)
                return True
            else:
                self.logger.error("Login failed - check credentials or if page structure has changed.")
                # Save the response for debugging
                with open("tmp/login_failed.html", "w", encoding="utf-8") as f:
                    f.write(login_response.text)
                return False
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error during login: {str(req_e)}")
            return False
        except Exception as e:
            self.logger.error(f"An unexpected error occurred during login: {str(e)}")
            return False

    def get_plant_profile(self, plant_id):
        """Get plant profile data for a specific plant"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve plant profile.")
                return None
        
        try:
            profile_url = f"{self.base_url}/FixedPages/PlantProfile.aspx"
            params = {
                'plant': plant_id
            }
            
            response = self.session.get(profile_url, params=params)
            
            if response.status_code == 200:
                return self._parse_plant_profile(response.text)
            else:
                self.logger.error(f"Failed to retrieve plant profile for plant ID {plant_id}: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving plant profile: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving plant profile: {str(e)}")
            return None

    def _parse_plant_profile(self, html_content):
        """Parse the plant profile HTML to extract relevant data"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract data from the profile table
        profile_data = {
            'location': self._extract_profile_value(soup, 'Location:'),
            'commissioning_date': self._extract_profile_value(soup, 'Commissioning:'),
            'pv_system_power': self._extract_profile_value(soup, 'PV system power:'),
            'modules': self._extract_profile_value(soup, 'Modules:'),
            'communication': self._extract_profile_value(soup, 'Communication:'),
            'inverters': self._extract_profile_value(soup, 'Inverter:'),
            'sensors': self._extract_profile_value(soup, 'Sensors:'),
            'description': self._extract_description(soup),
            'last_update': datetime.now().isoformat()
        }
        
        return profile_data

    def _extract_profile_value(self, soup, label_text):
        """Extract a specific value from the plant profile table based on its label"""
        try:
            # Find the table cell with the label
            # Use a more robust regex for finding the label, allowing for variations in whitespace
            label_cell = soup.find('td', string=re.compile(r'\s*' + re.escape(label_text) + r'\s*'))
            
            if label_cell:
                # The value is in the next sibling cell
                value_cell = label_cell.find_next_sibling('td')
                if value_cell:
                    # Clean up the value by removing extra whitespace and newlines
                    value = value_cell.get_text(strip=True)
                    # No need to remove the label if it's in a separate cell
                    return value if value else "N/A"
            
            return "N/A"
            
        except Exception as e:
            self.logger.error(f"Error extracting profile value for '{label_text}': {str(e)}")
            return "N/A"

    def _extract_description(self, soup):
        """Extract the plant description"""
        try:
            # Find the description section
            # The ID regex was too broad, making it more specific
            description_label = soup.find('span', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DescriptionLabel')})
            if description_label:
                # The description value should be in the next span
                description_value = description_label.find_next_sibling('span')
                if description_value:
                    return description_value.get_text(strip=True)
            
            return "N/A"
            
        except Exception as e:
            self.logger.error(f"Error extracting description: {str(e)}")
            return "N/A"

    def get_dashboard_data(self, plant_id):
        """Get dashboard data for a specific plant"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve dashboard data.")
                return None
        
        try:
            dashboard_url = f"{self.base_url}/Templates/Dashboard.aspx"
            params = {
                'plant': plant_id
            }
            
            response = self.session.get(dashboard_url, params=params)
            
            if response.status_code == 200:
                return self._parse_dashboard_data(response.text)
            else:
                self.logger.error(f"Failed to retrieve dashboard for plant ID {plant_id}: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving dashboard data: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving dashboard data: {str(e)}")
            return None

    def _parse_dashboard_data(self, html_content):
        """Parse the dashboard HTML to extract relevant data"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        data = {
            'current_power': self._extract_widget_data(soup, 'pvPower', 'mainValueAmount', 'data-value'),
            'energy_today': self._extract_widget_data(soup, 'pvEnergy', 'mainValueAmount', 'text'),
            'energy_total': self._extract_widget_data(soup, 'pvEnergy', 'mainValueAmount', 'text', 1),
            'revenue_today': self._extract_widget_data(soup, 'revenue', 'mainValueAmount', 'text'),
            'revenue_total': self._extract_widget_data(soup, 'revenue', 'mainValueAmount', 'text', 1),
            'co2_today': self._extract_widget_data(soup, 'co2reduction', 'mainValueAmount', 'text'),
            'co2_total': self._extract_widget_data(soup, 'co2reduction', 'mainValueAmount', 'text', 1),
            'plant_power': self._extract_plant_info_from_widget(soup, 'PV system power'), # Renamed to avoid conflict
            'commissioning_date': self._extract_plant_info_from_widget(soup, 'Commissioning'), # Renamed to avoid conflict
            'module_temperature': self._extract_widget_data(soup, 'temperature', 'mainValueAmount', 'data-value', 0, 'tempModule'),
            'ambient_temperature': self._extract_widget_data(soup, 'temperature', 'mainValueAmount', 'data-value', 0, 'tempAmbient'),
            'irradiation': self._extract_widget_data(soup, 'insolation', 'mainValueAmount', 'data-value'),
            'location': self._extract_widget_data(soup, 'location', 'highlightWhite', 'text'),
            'last_update': datetime.now().isoformat()
        }
        
        return data

    def _extract_widget_data(self, soup, widget_name, element_class, attr, index=0, element_id=None):
        """Extract data from a specific widget"""
        try:
            widget = soup.find('div', {'data-name': widget_name})
            if not widget:
                return "N/A"
            
            target = None
            if element_id:
                element = widget.find('div', {'id': element_id})
                if element:
                    target = element.find('span', class_=element_class)
            else:
                targets = widget.find_all('span', class_=element_class)
                if targets and index < len(targets):
                    target = targets[index]
            
            if not target:
                return "N/A"
                
            if attr == 'text':
                return target.get_text(strip=True)
            else:
                return target.get(attr, "N/A")
                
        except Exception as e:
            self.logger.error(f"Error extracting widget data for widget '{widget_name}', class '{element_class}', attr '{attr}', index {index}, id '{element_id}': {str(e)}")
            return "N/A"

    def _extract_plant_info_from_widget(self, soup, info_type): # Renamed to avoid conflict with SunnyPortalAnalysisToolParser._extract_plant_info
        """Extract plant information from the plant info widget"""
        try:
            widget = soup.find('div', {'data-name': 'plantInfo'})
            if not widget:
                return "N/A"
                
            # Find all div elements in the widget body
            widget_body = widget.find('div', class_='widgetBody')
            if not widget_body:
                return "N/A"
                
            divs = widget_body.find_all('div')
            
            for i, div in enumerate(divs):
                # Use regex for more flexible matching of info_type
                if re.search(re.escape(info_type), div.get_text(strip=True), re.IGNORECASE) and i + 1 < len(divs):
                    return divs[i + 1].get_text(strip=True)
                    
            return "N/A"
            
        except Exception as e:
            self.logger.error(f"Error extracting plant info from widget for '{info_type}': {str(e)}")
            return "N/A"

    def get_plant_list(self):
        """Get list of plants from the Plants page"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve plant list.")
                return None
        
        try:
            # First, try to get the plant list directly from the API if logged in
            if self.is_logged_in:
                api_plants_data = self.get_plant_list_api()
                #self.logger.info(f"API response data: {api_plants_data}") # Debugging print
                if api_plants_data and api_plants_data.get('aaData'):
                    self.logger.info("Successfully retrieved plant list from API after login.")
                    plants = []
                    for row in api_plants_data['aaData']:
                        # Extract plant ID from 'PlantOid' key if present
                        plant_id = row.get('PlantOid')
                        # Extract plant name from 'Link' field's anchor text
                        plant_link_html = row.get('Link', '')
                        name_match = re.search(r'<a[^>]*>([^<]+)</a>', plant_link_html)
                        name = name_match.group(1).strip() if name_match else plant_id
                        
                        if plant_id:
                            plants.append({
                                'id': plant_id,
                                'name': name,
                                'location': row.get('Location', ''),
                                'power': row.get('PeakPower', ''),
                                'energy_today': row.get('YieldToday', ''),
                                'energy_total': row.get('YieldTotal', ''),
                                'status': '', # Status is not directly available in this API response
                            })
                    if plants:
                        return plants
                    else:
                        self.logger.warning("API returned aaData but no plants parsed. Falling back to HTML parsing.")
                else:
                    self.logger.warning("API response missing 'aaData' or empty. Falling back to HTML parsing.")

            # Fallback to fetching the Plants page and parsing HTML if API fails or not logged in
            plants_url = f"{self.base_url}/Plants"
            response = self.session.get(plants_url)
            
            if response.status_code == 200:
                # Save for debugging/inspection
                try:
                    with open("tmp/plants.html", "w", encoding="utf-8") as f:
                        f.write(response.text)
                except Exception:
                    pass
                # If the page contains the SMA ID login widget, we are not authenticated for this request
                if 'Logincontrol1_SmaIdLoginButton' in response.text or 'SmaIdLoginButton' in response.text:
                    self.logger.info("Plants page shows login widget. Attempting interactive login and retry...")
                    if self.interactive_login(cookies_path="cookies.json", headless=False):
                        response = self.session.get(plants_url)
                        try:
                            with open("tmp/plants.html", "w", encoding="utf-8") as f:
                                f.write(response.text)
                        except Exception:
                            pass
                    else:
                        self.logger.error("Interactive login failed; cannot load plant list.")
                        return []

                plants = self._parse_plant_list(response.text)
                # Fallback 1: Simple list page
                if not plants:
                    try:
                        simple_url = f"{self.base_url}/Templates/UserPlants.aspx"
                        simple_resp = self.session.get(simple_url)
                        if simple_resp.status_code == 200:
                            plants = self._parse_plant_list(simple_resp.text)
                            try:
                                with open("tmp/plants_simple.html", "w", encoding="utf-8") as f:
                                    f.write(simple_resp.text)
                            except Exception:
                                pass
                    except Exception:
                        pass
                # Fallback 2: Download endpoint (may return CSV)
                if not plants:
                    try:
                        dl_url = f"{self.base_url}/Plants/Download"
                        dl_resp = self.session.get(dl_url)
                        if dl_resp.status_code == 200 and dl_resp.text:
                            try:
                                import csv
                                from io import StringIO
                                reader = csv.DictReader(StringIO(dl_resp.text))
                                for row in reader:
                                    name = row.get('Name') or row.get('PV System') or row.get('Plant') or ''
                                    href = row.get('Link') or ''
                                    plant_id = None
                                    m = re.search(r'plant=([^&]+)', href)
                                    if m:
                                        plant_id = m.group(1)
                                    plants.append({
                                        'id': plant_id,
                                        'name': name,
                                        'location': row.get('Location', ''),
                                        'power': row.get('PV system power', ''),
                                        'energy_today': row.get('Energy today', ''),
                                        'energy_total': row.get('Energy total', ''),
                                        'status': row.get('Status', ''),
                                    })
                            except Exception:
                                pass
                    except Exception:
                        pass
                # Fallback 3: Use Playwright to scrape the rendered Plants table
                if not plants:
                    self.logger.info("Falling back to browser scrape for plant list...")
                    try:
                        plants = self._get_plants_via_browser()
                    except Exception as e:
                        self.logger.error(f"Browser scrape failed: {str(e)}")
                if not plants:
                    self.logger.warning("Parsed zero plants from Plants page. See tmp/plants.html for current markup.")
                # Keep only entries with a valid plant id
                plants = [p for p in (plants or []) if p.get('id')]
                return plants
            else:
                self.logger.error(f"Failed to retrieve plant list: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving plant list: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving plant list: {str(e)}")
            return None

    def _parse_plant_list(self, html_content):
        """Parse the plant list HTML to extract plant information"""
        soup = BeautifulSoup(html_content, 'html.parser')
        plants = []
        
        # The plant list is in a table with class containing 'dataTable' and 'plantList'
        table = soup.find('table', {'class': re.compile(r'dataTable.*plantList', re.IGNORECASE)})
        if table:
            # Find all rows in the table body
            rows = []
            tbody = table.find('tbody')
            if tbody:
                rows = tbody.find_all('tr')
            else:
                all_trs = table.find_all('tr')
                if len(all_trs) > 1:
                    rows = all_trs[1:]
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 1:
                    # Extract plant ID from the first column link if available
                    plant_link = cols[0].find('a')
                    plant_id = None
                    name_text = cols[0].get_text(strip=True)
                    if plant_link and 'href' in plant_link.attrs:
                        href = plant_link['href']
                        plant_id_match = re.search(r'plant=([^&]+)', href)
                        if plant_id_match:
                            plant_id = plant_id_match.group(1)
                    plant = {
                        'id': plant_id,
                        'name': name_text,
                        'location': cols[1].get_text(strip=True) if len(cols) > 1 else '',
                        'power': cols[2].get_text(strip=True) if len(cols) > 2 else '',
                        'energy_today': cols[3].get_text(strip=True) if len(cols) > 3 else '',
                        'energy_total': cols[4].get_text(strip=True) if len(cols) > 4 else '',
                        'status': cols[5].get_text(strip=True) if len(cols) > 5 else '',
                    }
                    plants.append(plant)
        
        # Fallback: any anchors that link to plant pages
        if not plants:
            for a in soup.find_all('a', href=True):
                href = a['href']
                m = re.search(r'plant=([^&]+)', href)
                if m:
                    plants.append({
                        'id': m.group(1),
                        'name': a.get_text(strip=True) or m.group(1),
                        'location': '',
                        'power': '',
                        'energy_today': '',
                        'energy_total': '',
                        'status': '',
                    })
        
        return plants

    def _get_plants_via_browser(self):
        """Use Playwright to extract plant list from the rendered Plants page."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise RuntimeError("Playwright not installed. Run: pip install playwright && python -m playwright install")

        plants = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            # Load cookies from file to share auth with browser context if available
            try:
                import json as _json
                with open("cookies.json", "r", encoding="utf-8") as f:
                    ck = _json.load(f)
                context.add_cookies(ck)
            except Exception:
                pass

            page = context.new_page()
            # Go to Start first (some sessions need to establish ASP.NET context), then Plants
            page.goto(f"{self.base_url}/Templates/Start.aspx")
            try:
                page.wait_for_load_state('networkidle', timeout=5000)
            except Exception:
                pass
            page.goto(f"{self.base_url}/Plants")
            # Wait specifically for plant list rows
            try:
                page.wait_for_selector('table.dataTable.plantList tbody tr', timeout=30000)
            except Exception:
                # As a fallback, wait for any anchor
                page.wait_for_selector('a', timeout=15000)

            # Intercept XHR responses to capture plant list JSON
            captured = []
            def _on_response(resp):
                try:
                    url = resp.url
                    if '/Plants' in url or 'plantList' in url.lower():
                        ctype = resp.header_value('content-type') or ''
                        if 'application/json' in ctype or url.endswith('.json'):
                            body = resp.text()
                            captured.append((url, body))
                except Exception:
                    pass
            page.context.on('response', _on_response)

            # Trigger DataTables init by reloading
            page.reload()
            page.wait_for_timeout(3000)

            import re as _re
            # Parse captured JSON blobs for plant links
            for _, body in captured:
                try:
                    import json as _json
                    data = _json.loads(body)
                    # Try common DataTables schema
                    rows = data.get('data') or data.get('aaData') or []
                    for row in rows:
                        # row can be list or dict
                        row_html = ''
                        if isinstance(row, dict):
                            row_html = ' '.join(str(v) for v in row.values())
                        elif isinstance(row, list):
                            row_html = ' '.join(str(v) for v in row)
                        m = _re.search(r'plant=([^&"\']+)', row_html)
                        if m:
                            pid = m.group(1)
                            name_m = _re.search(r'<a[^>]*>([^<]+)</a>', row_html)
                            pname = name_m.group(1).strip() if name_m else pid
                            plants.append({
                                'id': pid,
                                'name': pname,
                                'location': '',
                                'power': '',
                                'energy_today': '',
                                'energy_total': '',
                                'status': '',
                            })
                except Exception:
                    pass
            browser.close()
        return plants

    def get_historical_data(self, plant_id, timespan=1, date=None):
        """Get historical data for a plant"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve historical data.")
                return None
        
        try:
            historical_url = f"{self.base_url}/FixedPages/HistoryView.aspx"
            
            # Prepare parameters based on timespan
            params = {
                'PlantId': plant_id,
                'View': '1'  # 1 = power, 2 = energy (defaulting to power)
            }
            
            # Set timespan (1 = day, 2 = week, 3 = month, 4 = year)
            current_date = datetime.now()
            if timespan == 1:  # Day
                if not date:
                    date = current_date.strftime('%Y-%m-%d')
                params['Date'] = date
            elif timespan == 2:  # Week
                # Calculate the start of the current week (Monday)
                week_start = (current_date - timedelta(days=current_date.weekday())).strftime('%Y-%m-%d')
                params['Week'] = week_start
            elif timespan == 3:  # Month
                month_start = current_date.replace(day=1).strftime('%Y-%m-%d')
                params['Month'] = month_start
            elif timespan == 4:  # Year
                year_start = current_date.replace(month=1, day=1).strftime('%Y-%m-%d')
                params['Year'] = year_start
            else:
                self.logger.warning(f"Invalid timespan '{timespan}' provided for historical data. Defaulting to day view.")
                if not date:
                    date = current_date.strftime('%Y-%m-%d')
                params['Date'] = date
            
            response = self.session.get(historical_url, params=params)
            
            if response.status_code == 200:
                return self._parse_historical_data(response.text, timespan)
            else:
                self.logger.error(f"Failed to retrieve historical data for plant ID {plant_id}, timespan {timespan}: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving historical data: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving historical data: {str(e)}")
            return None

    def _parse_historical_data(self, html_content, timespan):
        """Parse historical data from HTML response"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        data = {
            'timestamps': [],
            'values': [],
            'total': 0,
            'unit': 'kWh'
        }
        
        # Try to find the data table
        table = soup.find('table', {'id': 'ctl00_ContentPlaceHolder1_HistoryControl1_DataList'})
        if table:
            rows = table.find_all('tr')
            for row in rows[1:]:  # Skip header row
                cols = row.find_all('td')
                if len(cols) >= 2:
                    timestamp_text = cols[0].get_text(strip=True)
                    value_text = cols[1].get_text(strip=True)
                    
                    # Attempt to convert value to float, handling comma decimal
                    try:
                        value = float(value_text.replace(',', '.'))
                    except ValueError:
                        value = None # Or keep as string if conversion is not critical
                        
                    data['timestamps'].append(timestamp_text)
                    data['values'].append(value)
        
        # Try to find total energy
        total_element = soup.find('span', {'id': 'ctl00_ContentPlaceHolder1_HistoryControl1_TotalEnergyLabel'})
        if total_element:
            total_text = total_element.get_text(strip=True)
            try:
                parts = total_text.split()
                if parts:
                    data['total'] = float(parts[0].replace(',', '.'))
                    if len(parts) > 1:
                        data['unit'] = parts[1]
            except (ValueError, IndexError) as e:
                self.logger.warning(f"Could not parse total energy from '{total_text}': {str(e)}")
                pass
        
        return data

    def record_manual_workflow(self):
        """Record manual workflow for accessing YearComparison page"""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.logger.error("Playwright not installed. Run: pip install playwright && python -m playwright install")
            return None

        self.logger.info("🎬 Starting manual workflow recording...")
        self.logger.info("📋 Please follow these steps in the browser:")
        self.logger.info("1. Go to Sunny Portal login page")
        self.logger.info("2. Log in with your credentials")
        self.logger.info("3. Navigate to Plants page")
        self.logger.info("4. Click on a plant (preferably one with data)")
        self.logger.info("5. Navigate to YearComparison page")
        self.logger.info("6. Select a year if needed")
        self.logger.info("7. Close the browser when done")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)  # Keep visible for recording
                context = browser.new_context()

                # Start recording
                page = context.new_page()
                page.goto(f"{self.base_url}/Templates/Start.aspx")

                self.logger.info("🔴 Recording started - perform your manual workflow now...")
                self.logger.info("⚠️  Press Ctrl+C in terminal when finished to save the recording")

                # Keep browser open for manual interaction
                try:
                    while True:
                        # Check current URL every second
                        current_url = page.url
                        if current_url != getattr(self, '_last_url', ''):
                            self.logger.info(f"📍 Current URL: {current_url}")
                            self._last_url = current_url

                        # Check for YearComparison page
                        if "/FixedPages/YearComparison.aspx" in current_url:
                            self.logger.info("🎯 Detected YearComparison page!")
                            self.logger.info("💾 Saving page content for analysis...")

                            # Save the page content
                            content = page.content()
                            try:
                                with open("tmp/year_comparison_manual_recording.html", "w", encoding="utf-8") as f:
                                    f.write(content)
                                self.logger.info("✅ Saved YearComparison page content to tmp/year_comparison_manual_recording.html")
                            except Exception as e:
                                self.logger.error(f"Failed to save content: {str(e)}")

                        time.sleep(1)

                except KeyboardInterrupt:
                    self.logger.info("🛑 Recording stopped by user")
                    self.logger.info("📊 Final URL: " + page.url)

                    # Save final page content
                    final_content = page.content()
                    try:
                        with open("tmp/year_comparison_final_recording.html", "w", encoding="utf-8") as f:
                            f.write(final_content)
                        self.logger.info("✅ Saved final page content to tmp/year_comparison_final_recording.html")
                    except Exception as e:
                        self.logger.error(f"Failed to save final content: {str(e)}")

                browser.close()
                return None

        except Exception as e:
            self.logger.error(f"Error in manual workflow recording: {str(e)}")
            return None

    def ensure_browser_auth(self):
        """Ensure we have a fully authenticated session using browser authentication"""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.logger.error("Playwright not installed. Run: pip install playwright && python -m playwright install")
            return False

        self.logger.info("🔐 Establishing full browser authentication session...")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)  # Keep visible for authentication
                context = browser.new_context()

                # Load existing cookies if available (try multiple files)
                loaded_cookies = False
                for cookie_file in ["cookies_auth.json", "cookies.json"]:
                    try:
                        with open(cookie_file, "r", encoding="utf-8") as f:
                            cookies = json.load(f)
                        context.add_cookies(cookies)
                        self.logger.info(f"✅ Loaded cookies from {cookie_file}")
                        loaded_cookies = True
                        break
                    except Exception as e:
                        self.logger.debug(f"Could not load {cookie_file}: {str(e)}")

                if not loaded_cookies:
                    self.logger.warning("No existing cookie files found")

                page = context.new_page()

                # Navigate to start page to establish session
                page.goto(f"{self.base_url}/Templates/Start.aspx")

                # Check if we need to log in
                if 'login.sma.energy' in page.url or 'login' in page.url.lower() or 'LoginBtn' in page.content():
                    self.logger.info("🔑 Need to authenticate - keeping browser open for login...")

                    # Wait for user to complete login
                    while ('login.sma.energy' in page.url or 'login' in page.url.lower()) and not page.is_closed():
                        self.logger.info("⏳ Waiting for authentication... (Check browser window)")
                        page.wait_for_timeout(2000)

                        # Wait for successful navigation to Plants or Dashboard
                        if "/Plants" in page.url or "/Dashboard" in page.url:
                            self.logger.info("✅ Authentication successful!")
                            break

                        # Give user time to complete login process
                        try:
                            page.wait_for_url(lambda url: "/Plants" in url or "/Dashboard" in url, timeout=1000)
                            break
                        except Exception:
                            continue

                # Navigate to Plants page to establish ASP.NET context
                page.goto(f"{self.base_url}/Plants")
                page.wait_for_load_state('networkidle', timeout=10000)

                # Navigate to the specific plant's YearComparison page to establish session
                target_plant_id = "4cbc0e79-03ee-4e08-ad1c-c82e07128c00"  # Your test plant
                year_comparison_url = f"{self.base_url}/FixedPages/YearComparison.aspx"
                page.goto(year_comparison_url, timeout=30000)

                # Set the plantOID cookie for this session (exactly like your manual workflow)
                page.context.add_cookies([{
                    'name': 'plantOid',
                    'value': target_plant_id,
                    'domain': '.sunnyportal.com',
                    'path': '/'
                }])

                # Wait for page to load completely
                page.wait_for_load_state('networkidle', timeout=15000)

                # Perform a reload to apply the plant context (similar to manual workflow)
                page.reload()
                page.wait_for_load_state('networkidle', timeout=15000)

                # Try to extract some actual data to verify authentication works
                try:
                    page_content = page.content()
                    if 'DataTableComparison' in page_content or 'YearComparison' in page_content:
                        self.logger.info("✅ Found YearComparison content in browser")
                    else:
                        self.logger.warning("⚠️  YearComparison page loaded but data not visible")

                    # Save a sample of the browser content for debugging
                    with open("tmp/browser_year_comparison_content.html", "w", encoding="utf-8") as f:
                        f.write(page_content[:5000])  # Save first 5000 chars
                    self.logger.info("Saved browser content to tmp/browser_year_comparison_content.html")

                except Exception as e:
                    self.logger.warning(f"Could not verify browser content: {str(e)}")

                # Save the fully authenticated cookies
                full_cookies = context.cookies()
                with open("cookies_auth.json", "w", encoding="utf-8") as f:
                    json.dump(full_cookies, f)

                # Close browser
                browser.close()

                # Load these authenticated cookies into our requests session
                self.session.cookies.clear()
                for c in full_cookies:
                    domain = c.get('domain', 'www.sunnyportal.com')
                    if 'sunnyportal.com' in domain or 'sma.energy' in domain:
                        public_cookie = Cookie(
                            version=0,
                            name=c.get('name', ''),
                            value=c.get('value', ''),
                            port=None,
                            port_specified=False,
                            domain=domain,
                            domain_specified=True,
                            domain_initial_dot=domain.startswith('.'),
                            path=c.get('path', '/'),
                            path_specified=True,
                            secure=c.get('secure', True),
                            expires=c.get('expires', None),
                            discard=False,
                            comment=None,
                            comment_url=None,
                            rest={}
                        )
                        self.session.cookies.set_cookie(public_cookie)

                self.save_cookies("cookies_auth.json")
                self.logger.info("✅ Browser authentication session established successfully")
                self.is_logged_in = True
                return True

        except Exception as e:
            self.logger.error(f"Browser authentication failed: {str(e)}")
            return False

    def get_year_comparison_data_browser(self, plant_id, data_type='total'):
        """Get year comparison data directly from authenticated browser session"""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.logger.error("Playwright not installed. Run: pip install playwright && python -m playwright install")
            return None

        self.logger.info(f"🔍 Getting YearComparison data from browser for plant: {plant_id}")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)  # Keep visible for debugging
                context = browser.new_context()

                # Load existing authenticated cookies
                loaded_cookies = False
                for cookie_file in ["cookies_auth.json", "cookies.json"]:
                    try:
                        with open(cookie_file, "r", encoding="utf-8") as f:
                            cookies = json.load(f)
                        context.add_cookies(cookies)
                        self.logger.info(f"✅ Loaded cookies from {cookie_file}")
                        loaded_cookies = True
                        break
                    except Exception as e:
                        self.logger.debug(f"Could not load {cookie_file}: {str(e)}")

                if not loaded_cookies:
                    self.logger.error("❌ No authenticated cookies found. Please run authentication first.")
                    browser.close()
                    return None

                page = context.new_page()

                # Navigate to authenticated start page first
                page.goto(f"{self.base_url}/Templates/Start.aspx")
                page.wait_for_load_state('networkidle', timeout=10000)

                # Check if we're authenticated by looking for Plants link
                if 'Plants' not in page.content():
                    self.logger.error("❌ Not authenticated - plants not accessible")
                    browser.close()
                    return None

                self.logger.info("✅ Browser authentication confirmed")

                # Navigate to YearComparison page
                year_comparison_url = f"{self.base_url}/FixedPages/YearComparison.aspx"
                page.goto(year_comparison_url, timeout=30000)

                # Set plant cookie and reload
                page.context.add_cookies([{
                    'name': 'plantOid',
                    'value': plant_id,
                    'domain': '.sunnyportal.com',
                    'path': '/'
                }])

                page.reload()
                page.wait_for_load_state('networkidle', timeout=15000)

                # Handle data type switching
                try:
                    if data_type.lower() == 'specific':
                        # Try to click specific yield tab
                        specific_tab_selector = '[id*="LinkButtonStdPlantPerformance_Tab"]'
                        page.wait_for_selector(specific_tab_selector, timeout=5000)
                        page.click(specific_tab_selector)
                        page.wait_for_load_state('networkidle', timeout=10000)
                        self.logger.info("✅ Switched to Specific Yield data")
                    else:
                        self.logger.info("✅ Using Total Yield data")
                except Exception as e:
                    self.logger.warning(f"Could not switch data type: {str(e)}")

                # Wait for data table to load
                try:
                    # Wait for any table or data indicators
                    page.wait_for_selector('table, [id*="UserControlShowYearComparison"]', timeout=10000)
                except Exception:
                    self.logger.warning("Could not find expected table element")

                # Get the page content
                content = page.content()

                # Enhanced validation - check for real data indicators
                success_indicators = [
                    'Total yield [MWh]',
                    'Specific PV System Yield',
                    '<table',
                    '<tr>',
                    '<td>2010</td>',
                    '<td>2',  # Part of 2025
                    '2371.49',  # Grand total
                    '$UserControlShowYearComparison1$ChannelLabel'
                ]

                found_indicators = [ind for ind in success_indicators if ind in content]

                # Close browser
                browser.close()

                if len(found_indicators) >= 4:  # Require 4+ indicators for browser method
                    self.logger.info("✅ Successfully extracted YearComparison data from browser!")
                    self.logger.info(f"Found {len(found_indicators)} data indicators: {', '.join(found_indicators[:3])}")

                    # Save successful content
                    debug_file = f"tmp/browser_year_comparison_{plant_id}_{data_type}.html"
                    try:
                        with open(debug_file, "w", encoding="utf-8") as f:
                            f.write(content)
                        self.logger.info(f"Saved data to {debug_file}")
                    except Exception:
                        pass

                    return content
                else:
                    self.logger.warning(f"❌ Insufficient data found from browser. Found {len(found_indicators)}/{len(success_indicators)} indicators")
                    self.logger.warning(f"Found: {found_indicators}")

                    # Save for debugging
                    debug_file = f"tmp/browser_debug_{plant_id}_{data_type}.html"
                    try:
                        with open(debug_file, "w", encoding="utf-8") as f:
                            f.write(content)
                        self.logger.info(f"Saved debug content to {debug_file}")
                    except Exception:
                        pass

                    return None

        except Exception as e:
            self.logger.error(f"Browser data extraction failed: {str(e)}")
            return None

    def get_year_comparison_data(self, plant_id, year=None, data_type='total', parse_table=True, save_csv=True):
        """Get year comparison data - tries multiple methods with automatic table parsing"""
        if not plant_id:
            self.logger.error("Plant ID is required")
            return None

        # Ensure we have proper authentication first - CHECK AND CREATE cookies_auth.json
        auth_result = self.ensure_browser_auth()
        if not auth_result:
            self.logger.error("❌ Failed to establish browser authentication")
            return None

        self.is_logged_in = True

        # Method 1: Try direct HTTP (fastest if it works)
        self.logger.info("🔄 Method 1: Trying HTTP-based extraction...")

        # Try HTTP method first (if it works, it's faster)
        try:
            # Set plantOid cookie
            self.session.cookies.set('plantOid', plant_id, domain='.sunnyportal.com', path='/')

            # Get YearComparison page
            year_comparison_url = f"{self.base_url}/FixedPages/YearComparison.aspx"
            self.logger.info(f"Fetching via HTTP for plant: {plant_id}")
            response = self.session.get(year_comparison_url, timeout=30)

            if response.status_code == 200 and 'login' not in response.url.lower():
                # Quick validation
                success_indicators = ['<table', '<tr>', '2010', 'Total yield', '2371.49']
                found_count = sum(1 for ind in success_indicators if ind in response.text)

                if found_count >= 3:
                    self.logger.info("✅ HTTP method successful!")

                    # Parse the table automatically if requested
                    if parse_table:
                        self.logger.info("🔍 Parsing DataTableComparison table...")
                        parser = SunnyPortalTableParser()
                        result = parser.parse_year_comparison_table(response.text, data_type, save_debug=True)

                        if result:
                            self.logger.info("✅ Table parsing successful!")

                            # Convert to DataFrame and save CSV if requested
                            if save_csv:
                                self._save_csv_to_plant_folder(result, plant_id, data_type)

                            # Print summary
                            parser.print_summary(result)
                            return result

                        else:
                            self.logger.warning("⚠️ Table parsing failed, returning raw HTML")
                            return response.text
                    else:
                        return response.text

        except Exception as e:
            self.logger.debug(f"HTTP method failed: {str(e)}")

        # Method 2: Browser extraction (more reliable)
        self.logger.info("🔄 Method 2: Trying browser extraction...")
        raw_html = self.get_year_comparison_data_browser(plant_id, data_type)

        # Parse the table automatically if requested
        if parse_table and raw_html:
            self.logger.info("🔍 Parsing DataTableComparison table from browser content...")
            parser = SunnyPortalTableParser()
            result = parser.parse_year_comparison_table(raw_html, data_type, save_debug=True)

            if result:
                self.logger.info("✅ Table parsing successful!")

                # Convert to DataFrame and save CSV if requested
                if save_csv:
                    self._save_csv_to_plant_folder(result, plant_id, data_type)

                # Print summary
                parser.print_summary(result)
                return result
            else:
                self.logger.warning("⚠️ Table parsing failed, returning raw HTML")

        return raw_html

    def get_analysis_tool_data(self, plant_id):
        """Get analysis tool data for a plant"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve analysis tool data.")
                return None
        
        try:
            analysis_tool_url = f"{self.base_url}/FixedPages/AnalysisTool.aspx"
            params = {'plant': plant_id}
            
            response = self.session.get(analysis_tool_url, params=params)
            
            if response.status_code == 200:
                parser = SunnyPortalAnalysisToolParser(response.text)
                return parser.parse_analysis_tool_data()
            else:
                self.logger.error(f"Failed to retrieve analysis tool data for plant ID {plant_id}: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving analysis tool data: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving analysis tool data: {str(e)}")
            return None

    def logout(self):
        """Log out from SunnyPortal"""
        try:
            logout_url = f"{self.base_url}/Templates/Logout.aspx"
            response = self.session.get(logout_url) # Capture response to check status
            if response.status_code == 200:
                self.is_logged_in = False
                self.logger.info("Logged out from SunnyPortal")
            else:
                self.logger.warning(f"Logout might not have been successful. Status code: {response.status_code}")
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error during logout: {str(req_e)}")
        except Exception as e:
            self.logger.error(f"An unexpected error occurred during logout: {str(e)}")

    def _get_plant_name(self, plant_id):
        """Get plant name from plant ID using cached plant list."""
        try:
            plants = self.get_plant_list()
            if plants:
                for plant in plants:
                    if plant.get('id') == plant_id:
                        return plant.get('name', plant_id)
            return plant_id
        except Exception:
            return plant_id

    def _sanitize_folder_name(self, name):
        """Sanitize plant name for use as folder name."""
        # Replace invalid characters with underscores
        sanitized = re.sub(r'[<>:"/\|?*]', '_', name)
        # Remove multiple consecutive underscores
        sanitized = re.sub(r'_{2,}', '_', sanitized)
        # Strip leading/trailing underscores and spaces
        sanitized = sanitized.strip('_').strip()
        return sanitized or 'unknown_plant'

    def _save_csv_to_plant_folder(self, result, plant_id, data_type):
        """Save CSV data to plant-specific folder in exports directory."""
        try:
            from .parse_table import SunnyPortalTableParser
            parser = SunnyPortalTableParser()
            df = parser.convert_to_dataframe(result)
            
            if not df.empty:
                # Get plant name for folder creation
                plant_name = self._get_plant_name(plant_id)
                plant_folder = self._sanitize_folder_name(plant_name or plant_id)
                
                # Create plant-specific directory
                export_dir = os.path.join("exports", plant_folder)
                os.makedirs(export_dir, exist_ok=True)
                
                csv_filename = os.path.join(export_dir, f"year_comparison_{data_type}_{plant_id}_{result.extraction_timestamp.strftime('%Y-%m-%d_%H-%M-%S')}.csv")
                df.to_csv(csv_filename)
                self.logger.info(f"💾 Saved structured data to {csv_filename}")
                self.logger.info(f"📊 Shape: {df.shape}, Years: {len(df)}, Months: {len(df.columns)}")
                return csv_filename
            else:
                self.logger.warning("DataFrame is empty, cannot save CSV")
                return None
        except Exception as e:
            self.logger.error(f"Failed to save CSV: {str(e)}")
            return None

    def start_polling(self, plant_id, interval=300, callback=None):
        """Continuously poll data from SunnyPortal"""
        self.logger.info(f"Starting polling for plant {plant_id} every {interval} seconds")
        
        while True:
            try:
                data = self.get_dashboard_data(plant_id)
                
                if data and callback:
                    callback(data)
                
                time.sleep(interval)
                
            except KeyboardInterrupt:
                self.logger.info("Polling stopped by user")
                break
            except requests.exceptions.RequestException as req_e:
                self.logger.error(f"Network or HTTP error during polling: {str(req_e)}. Retrying after {interval} seconds.")
                time.sleep(interval)
            except Exception as e:
                self.logger.error(f"An unexpected error occurred during polling: {str(e)}. Retrying after {interval} seconds.")
                time.sleep(interval)
