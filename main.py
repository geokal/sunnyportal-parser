import json
import os
import logging
from datetime import datetime, timedelta
import time
import pandas as pd

from sunnyportal_parser import SunnyPortalAPI, SunnyPortalYearComparisonParser, SunnyPortalAnalysisToolParser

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
            import pathlib
            OUTPUT_DIR = pathlib.Path(__file__).parent.resolve() / "exports"
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

            # Get plant list
            plants = api.get_plant_list() or []
            if plants:
                print(f"Found {len(plants)} plants:")
                for plant in plants:
                    print(f"  - {plant['name']} (ID: {plant.get('id', 'N/A')})")

                # Iterate all plants and export data
                for plant in plants:
                    plant_id = plant.get('id')
                    plant_name = plant.get('name', 'unknown').replace('/', '-')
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
                        with open(os.path.join(OUTPUT_DIR, f"{plant_name}_dashboard.json"), "w", encoding="utf-8") as f:
                            json.dump(dashboard_data, f, indent=2)
                        print(f"Dashboard data written for {plant_name}")
                    except Exception as e:
                        print(f"Failed to write dashboard data for {plant_name}: {e}")

                    # Historical (day). You can repeat for week=2, month=3, year=4
                    historical_day = api.get_historical_data(plant_id, timespan=1) or {}
                    print(f"Writing historical day data for {plant_name}...")
                    try:
                        with open(os.path.join(OUTPUT_DIR, f"{plant_name}_historical_day.json"), "w", encoding="utf-8") as f:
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
                            df_all_years.to_csv(os.path.join(OUTPUT_DIR, f"{plant_name}_year_comparison_2012-2018.csv"), index=False)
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
                                df_devices.to_csv(os.path.join(OUTPUT_DIR, f"{plant_name}_devices.csv"), index=False)
                                print(f"Devices CSV written for {plant_name}")
                            except Exception as e:
                                print(f"Failed to write devices CSV for {plant_name}: {e}")

                print("\nExport complete.")
            
            # Uncomment to start continuous polling
            # if plants and plants[0].get('id'):
            #     print(f"\n--- Starting Polling for ID: {plants[0]['id']} ---")
            #     api.start_polling(plants[0]['id'], interval=60, callback=data_callback) # Reduced interval for quicker testing
            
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
