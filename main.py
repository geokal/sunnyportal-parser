import json
import logging
from datetime import datetime, timedelta
import time
import pandas as pd

from sunnyportal_parser import SunnyPortalAPI, SunnyPortalYearComparisonParser, SunnyPortalAnalysisToolParser

# Example usage and test class
if __name__ == "__main__":
    # Configuration - you would need to fill in your actual credentials
    USERNAME = "kalpgiorgos@gmail.com"
    PASSWORD = "2010gakis41"
    
    # Create API instance
    api = SunnyPortalAPI(USERNAME, PASSWORD)
    
    # Define a simple callback function for polling
    def data_callback(data):
        print(f"New data received: {json.dumps(data, indent=2)}") # Use json.dumps for pretty printing
    
    try:
        # Test login
        if api.login():
            print("Login successful!")
            
            # Get plant list
            plants = api.get_plant_list()
            if plants:
                print(f"Found {len(plants)} plants:")
                for plant in plants:
                    print(f"  - {plant['name']} (ID: {plant.get('id', 'N/A')})")
                
                # Get plant profile for the first plant
                if plants and plants[0].get('id'):
                    plant_id = plants[0]['id']
                    print(f"\n--- Getting Plant Profile for ID: {plant_id} ---")
                    profile_data = api.get_plant_profile(plant_id)
                    if profile_data:
                        print(f"Plant Profile: {json.dumps(profile_data, indent=2)}")
                    else:
                        print("Failed to retrieve plant profile.")
                
                # Get dashboard data for the first plant
                if plants and plants[0].get('id'):
                    plant_id = plants[0]['id']
                    print(f"\n--- Getting Dashboard Data for ID: {plant_id} ---")
                    dashboard_data = api.get_dashboard_data(plant_id)
                    if dashboard_data:
                        print(f"Dashboard Data: {json.dumps(dashboard_data, indent=2)}")
                    else:
                        print("Failed to retrieve dashboard data.")
                    
                    # Get historical data for today
                    print(f"\n--- Getting Historical Data (Day) for ID: {plant_id} ---")
                    historical = api.get_historical_data(plant_id, timespan=1)
                    if historical:
                        print(f"Historical Data: {json.dumps(historical, indent=2)}")
                    else:
                        print("Failed to retrieve historical data.")
                    
                    # Get year comparison data
                    print(f"\n--- Getting Year Comparison Data for ID: {plant_id} ---")
                    year_comparison = api.get_year_comparison_data(plant_id)
                    if year_comparison:
                        print(f"Year Comparison Data: {json.dumps(year_comparison, indent=2)}")
                        # Test get_dataframe for year comparison
                        parser = SunnyPortalYearComparisonParser("") # Dummy parser, actual data comes from API call
                        parser.data = year_comparison # Assign the fetched data
                        df_year_comparison = parser.get_dataframe()
                        if not df_year_comparison.empty:
                            print("\nYear Comparison DataFrame:")
                            print(df_year_comparison.to_string())
                        else:
                            print("Year Comparison DataFrame is empty.")
                    else:
                        print("Failed to retrieve year comparison data.")
                    
                    # Get analysis tool data
                    print(f"\n--- Getting Analysis Tool Data for ID: {plant_id} ---")
                    analysis_tool = api.get_analysis_tool_data(plant_id)
                    if analysis_tool:
                        print(f"Analysis Tool Data: {json.dumps(analysis_tool, indent=2)}")
                        # Test get_device_dataframe for analysis tool
                        parser = SunnyPortalAnalysisToolParser("") # Dummy parser
                        parser.data = analysis_tool # Assign the fetched data
                        df_devices = parser.get_device_dataframe()
                        if not df_devices.empty:
                            print("\nDevice DataFrame:")
                            print(df_devices.to_string())
                        else:
                            print("Device DataFrame is empty.")
                    else:
                        print("Failed to retrieve analysis tool data.")
            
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
