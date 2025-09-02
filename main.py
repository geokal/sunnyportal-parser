import json
import os
import logging
from datetime import datetime, timedelta
import time
import pandas as pd

from sunnyportal_parser import SunnyPortalAPI, SunnyPortalYearComparisonParser, SunnyPortalAnalysisToolParser
from playwright.sync_api import sync_playwright
import pathlib
import json
import time

def get_plant_ids_from_plants_page():
    plant_ids = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://www.sunnyportal.com/Plants")
        # Wait for the Plants page to fully load
        page.wait_for_selector('table.dataTable.plantList', timeout=30000)
        print("Loaded live Plants page")

        # Handle consent manager popup if present
        try:
            consent_button = page.wait_for_selector('button[data-cmp="accept"]', timeout=5000)
            if consent_button:
                consent_button.click()
                print("Accepted consent manager popup")
                page.wait_for_timeout(2000)
                # Also accept any additional consent dialogs if present
                additional_accept = page.query_selector('button[data-cmp="accept"]')
                if additional_accept:
                    additional_accept.click()
                    print("Accepted additional consent popup")
                    page.wait_for_timeout(2000)
                # Accept cookie banner if present
                try:
                    cookie_accept = page.query_selector('button#onetrust-accept-btn-handler')
                    if cookie_accept:
                        cookie_accept.click()
                        print("Accepted cookie banner")
                        page.wait_for_timeout(2000)
                except Exception:
                    pass
        except Exception:
            # Consent popup not present, continue
            pass

        # Intercept XHR responses to capture plant list JSON
        captured = []
        def _on_response(resp):
            try:
                url = resp.url
                if '/Plants/GetPlantList' in url:
                    ctype = resp.headers.get('content-type') or ''
                    if 'application/json' in ctype:
                        body = resp.text()
                        captured.append(body)
            except Exception:
                pass
        page.on('response', _on_response)

        # Wait some time to allow XHR to complete
        page.wait_for_timeout(5000)

        plant_ids = []
        if captured:
            import json
            data = json.loads(captured[-1])
            aaData = data.get('aaData') or data.get('data') or []
            for plant in aaData:
                plant_id = plant.get('PlantOid') or plant.get('PlantId')
                if plant_id:
                    plant_ids.append(plant_id)
                    print(f"Captured plant ID: {plant_id}")
        else:
            print("No plant list JSON captured")

        # Extract cookies from Playwright context and set in requests session
        cookies = context.cookies()
        from sunnyportal_parser.api import SunnyPortalAPI
        api = SunnyPortalAPI("dummy", "dummy")  # Create dummy instance to access session
        for c in cookies:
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
                api.session.cookies.set_cookie(cookie)
                print(f"Injected cookie into requests session: {cookie.name}={cookie.value}")

        browser.close()
        return plant_ids

# Example usage and test class
if __name__ == "__main__":
    # Configuration - you would need to fill in your actual credentials
    USERNAME = "kalpgiorgos@gmail.com"
    PASSWORD = "mbuL$*Dw0SLs2H"
    
    # Create API instance
    api = SunnyPortalAPI(USERNAME, PASSWORD)
    
    # Define a simple callback function for polling
    def data_callback(data):
        print(f"New data received: {json.dumps(data, indent=2)}") # Use json.dumps for pretty printing
    
    try:
        # Test login: reuse cookies or open a browser for interactive login
        if api.login(cookies_path="cookies.json", use_interactive=True):
            print("Login successful!")
            
            # Prepare output directory
            OUTPUT_DIR = pathlib.Path(__file__).parent.resolve() / "exports"
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

            # Get plant list from API
            plant_list = api.get_plant_list_api()
            if not plant_list:
                print("Failed to retrieve plant list from API.")
                exit(1)

            # Extract the actual plant data list from the API response
            plants_data = plant_list.get('aaData') or plant_list.get('data') or []
            print(f"Found {len(plants_data)} plants from API")

            # Iterate all plants and export data
            for plant in plants_data:
                plant_id = plant.get('PlantOid') or plant.get('PlantId') or plant.get('id') or plant.get('ID')
                plant_name = plant.get('PlantName') or plant.get('Name') or plant.get('name') or f"plant_{plant_id}"
                if not plant_id:
                    continue

                print(f"\n=== Exporting for {plant_name} ({plant_id}) ===")

                # Plant profile
                profile_data = api.get_plant_profile(plant_id) or {}
                print(f"Writing profile data for {plant_name}...")
                try:
                    with open(OUTPUT_DIR / f"{plant_name}_profile.json", "w", encoding="utf-8") as f:
                        json.dump(profile_data, f, indent=2)
                    print(f"Profile data written for {plant_name}")
                except Exception as e:
                    print(f"Failed to write profile data for {plant_name}: {e}")

                # Dashboard
                dashboard_data = api.get_dashboard_data(plant_id) or {}
                print(f"Writing dashboard data for {plant_name}...")
                try:
                    with open(OUTPUT_DIR / f"{plant_name}_dashboard.json", "w", encoding="utf-8") as f:
                        json.dump(dashboard_data, f, indent=2)
                    print(f"Dashboard data written for {plant_name}")
                except Exception as e:
                    print(f"Failed to write dashboard data for {plant_name}: {e}")

                # Historical (day). You can repeat for week=2, month=3, year=4
                historical_day = api.get_historical_data(plant_id, timespan=1) or {}
                print(f"Writing historical day data for {plant_name}...")
                try:
                    with open(OUTPUT_DIR / f"{plant_name}_historical_day.json", "w", encoding="utf-8") as f:
                        json.dump(historical_day, f, indent=2)
                    print(f"Historical day data written for {plant_name}")
                except Exception as e:
                    print(f"Failed to write historical day data for {plant_name}: {e}")

                # Year comparison (2012–2018) → combined DataFrame CSV
                dfs_years = []
                for year in range(2012, 2019):
                    yc = api.get_year_comparison_data(plant_id, year=year) or {}
                    if yc:
                        yc_parser = SunnyPortalYearComparisonParser("")
                        yc_parser.data = yc
                        df_yc = yc_parser.get_dataframe()
                        if not df_yc.empty:
                            # Ensure a Year column exists and matches the requested year
                            if 'Year' not in df_yc.columns:
                                df_yc['Year'] = year
                            dfs_years.append(df_yc)
                if dfs_years:
                    df_all_years = pd.concat(dfs_years, ignore_index=True)
                    try:
                        df_all_years.to_csv(OUTPUT_DIR / f"{plant_name}_year_comparison_2012-2018.csv", index=False)
                        print(f"Year comparison CSV written for {plant_name}")
                    except Exception as e:
                        print(f"Failed to write year comparison CSV for {plant_name}: {e}")

                # Analysis tool → devices DataFrame CSV
                at = api.get_analysis_tool_data(plant_id) or {}
                if at:
                    at_parser = SunnyPortalAnalysisToolParser("")
                    at_parser.data = at
                    df_devices = at_parser.get_device_dataframe()
                    if not df_devices.empty:
                        try:
                            df_devices.to_csv(OUTPUT_DIR / f"{plant_name}_devices.csv", index=False)
                            print(f"Devices CSV written for {plant_name}")
                        except Exception as e:
                            print(f"Failed to write devices CSV for {plant_name}: {e}")

            print("\nExport complete.")
        
        else:
            print("Login failed!")
            
    except Exception as main_e:
        print(f"An error occurred in the main execution block: {str(main_e)}")
    finally:
        # Always logout when done
        if api.is_logged_in:
            api.logout()
        else:
            print("Not logged in, no need to logout.")
