import requests
import json
import logging
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup
import re
import pandas as pd # Added pandas for DataFrame operations if any are moved here, or for general utility
from urllib.parse import urlparse, parse_qs, urlencode # Keep if used for URL manipulation

from .year_comparison_parser import SunnyPortalYearComparisonParser
from .analysis_tool_parser import SunnyPortalAnalysisToolParser

class SunnyPortalAPI:
    def __init__(self, username, password):
        self.username = username
        self.password = password
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.base_url = "https://www.sunnyportal.com"
        self.auth_url = "https://login.sma.energy"
        self.is_logged_in = False
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        logger = logging.getLogger('SunnyPortalAPI')
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        return logger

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

    def login(self):
        """Authenticate with SunnyPortal using SMA ID (Keycloak) authentication"""
        try:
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
                # The button might have a direct href or use JavaScript
                href = sma_id_button.get('href', '')
                if href.startswith('javascript:'):
                    # Extract URL from JavaScript
                    url_match = re.search(r"window\.location\.href='([^']+)'", href)
                    if url_match:
                        auth_url = url_match.group(1)
                    else:
                        # Fallback: Try to construct the OAuth URL manually if JS parsing fails
                        self.logger.warning("Could not extract auth URL from JavaScript. Using fallback URL.")
                        auth_url = f"{self.auth_url}/auth/realms/SMA/protocol/openid-connect/auth?response_type=code&client_id=SunnyPortalClassic&redirect_uri=https%3A%2F%2Fwww.sunnyportal.com%2FTemplates%2FStart.aspx&ui_locales=en"
                else:
                    auth_url = href
                    
                # Step 3: Follow the OAuth authorization URL
                auth_response = self.session.get(auth_url, allow_redirects=True)
                
                if auth_response.status_code != 200:
                    self.logger.error(f"Failed to retrieve auth page: {auth_response.status_code}. Content: {auth_response.text[:500]}")
                    return False
                auth_response_text = auth_response.text
                
            # Step 4: Extract the login form details
            form_data = self._extract_hidden_fields(auth_response_text)
            
            # Add login credentials to form data
            form_data.update({
                'username': self.username,
                'password': self.password,
                'rememberMe': 'on'
            })
            
            # Find the form action URL
            soup = BeautifulSoup(auth_response_text, 'html.parser')
            login_form = soup.find('form', {'name': 'loginForm'})
            if not login_form:
                self.logger.error("Login form not found on auth page. Check page structure.")
                return False
                
            form_action = login_form.get('action')
            if not form_action:
                self.logger.error("Login form action URL not found.")
                return False
            if not form_action.startswith('http'):
                form_action = f"{self.auth_url}{form_action}"
                
            # Step 5: Submit the login form
            login_response = self.session.post(form_action, data=form_data, allow_redirects=True)
            
            # Step 6: Check if login was successful
            # Look for indicators of successful login, e.g., redirect to PlantOverview or presence of specific elements
            if "PlantOverview" in login_response.text or "Plants" in login_response.text or "Dashboard" in login_response.url:
                self.is_logged_in = True
                self.logger.info("Successfully logged in to SunnyPortal")
                return True
            else:
                self.logger.error("Login failed - check credentials or if page structure has changed.")
                # Save the response for debugging
                with open("login_failed.html", "w", encoding="utf-8") as f:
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
            plants_url = f"{self.base_url}/Plants"
            response = self.session.get(plants_url)
            
            if response.status_code == 200:
                return self._parse_plant_list(response.text)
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
        
        # The plant list is in a table with class 'dataTable plantList'
        table = soup.find('table', {'class': 'dataTable plantList'})
        if table:
            # Find all rows in the table body
            # Ensure robust handling if tbody is missing or rows are structured differently
            rows = []
            tbody = table.find('tbody')
            if tbody:
                rows = tbody.find_all('tr')
            else:
                # Fallback if no tbody, assume rows are direct children after a potential header row
                all_trs = table.find_all('tr')
                if len(all_trs) > 1: # If there's more than just a header
                    rows = all_trs[1:] # Skip the first row assuming it's a header
            
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 6:  # Assuming at least 6 columns are expected
                    # Extract plant ID from the link if available
                    plant_link = cols[0].find('a')
                    plant_id = None
                    if plant_link and 'href' in plant_link.attrs:
                        href = plant_link['href']
                        plant_id_match = re.search(r'plant=([^&]+)', href)
                        if plant_id_match:
                            plant_id = plant_id_match.group(1)
                    
                    plant = {
                        'id': plant_id,
                        'name': cols[0].get_text(strip=True),
                        'location': cols[1].get_text(strip=True) if len(cols) > 1 else '',
                        'power': cols[2].get_text(strip=True) if len(cols) > 2 else '',
                        'energy_today': cols[3].get_text(strip=True) if len(cols) > 3 else '',
                        'energy_total': cols[4].get_text(strip=True) if len(cols) > 4 else '',
                        'status': cols[5].get_text(strip=True) if len(cols) > 5 else '',
                    }
                    plants.append(plant)
        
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

    def get_year_comparison_data(self, plant_id, year=None):
        """Get year comparison data for a plant"""
        if not self.is_logged_in:
            self.logger.info("Not logged in. Attempting to log in...")
            if not self.login():
                self.logger.error("Failed to log in, cannot retrieve year comparison data.")
                return None
        
        try:
            year_comparison_url = f"{self.base_url}/FixedPages/YearComparison.aspx"
            params = {'plant': plant_id}
            
            if year:
                params['year'] = year
                
            response = self.session.get(year_comparison_url, params=params)
            
            if response.status_code == 200:
                parser = SunnyPortalYearComparisonParser(response.text)
                return parser.parse_year_comparison_data()
            else:
                self.logger.error(f"Failed to retrieve year comparison for plant ID {plant_id}, year {year}: {response.status_code}. Content: {response.text[:500]}")
                return None
                
        except requests.exceptions.RequestException as req_e:
            self.logger.error(f"Network or HTTP error retrieving year comparison data: {str(req_e)}")
            return None
        except Exception as e:
            self.logger.error(f"An unexpected error occurred retrieving year comparison data: {str(e)}")
            return None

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
