import os
import pandas as pd
from sunnyportal_parser.api import SunnyPortalAPI
from sunnyportal_parser.year_comparison_parser import SunnyPortalYearComparisonParser

def main():
    # User credentials - replace with actual username and password
    username = os.getenv("SUNNYPORTAL_USERNAME", "your_username")
    password = os.getenv("SUNNYPORTAL_PASSWORD", "your_password")

    api = SunnyPortalAPI(username, password)

    # Login to SunnyPortal
    if not api.login():
        print("Login failed. Please check your credentials.")
        return

    # Get the list of plants
    plants = api.get_plant_list()
    if not plants:
        print("No plants found or failed to retrieve plant list.")
        return

    print(f"Found {len(plants)} plants.")

    # Directory to save CSV exports
    export_dir = "exports"
    os.makedirs(export_dir, exist_ok=True)

    # Years range for data collection
    start_year = 2011
    end_year = 2018

    # Focus on first plant only for debugging
    if plants:
        plant = plants[0]  # Process only the first plant
        plant_id = plant['id']
        plant_name = plant['name'].replace(" ", "_").replace("/", "_")
        print(f"Processing FIRST plant only: {plant_name} (ID: {plant_id})")

        # Comment out the loop for all plants - we'll focus on one plant first
        # for plant in plants:
        #     plant_id = plant['id']
        #     plant_name = plant['name'].replace(" ", "_").replace("/", "_")
        #     print(f"Processing plant: {plant_name} (ID: {plant_id})")

        all_years_data = []

        for year in range(start_year, end_year + 1):
            print(f"  Fetching year comparison data for year {year}...")
            year_html = api.get_year_comparison_data(plant_id, year=year)
            if year_html:
                # The API returns a dict with keys including 'year_comparison_html' or raw HTML string
                # If dict, extract the HTML content string
                html_content = year_html
                if isinstance(year_html, dict):
                    # Try common keys that might contain HTML content
                    html_content = year_html.get('html') or year_html.get('year_comparison_html') or str(year_html)
                # Ensure html_content is a string
                if not isinstance(html_content, str):
                    html_content = str(html_content)
                parser = SunnyPortalYearComparisonParser(html_content)
                parsed_data = parser.parse_year_comparison_data()
                if 'error' in parsed_data:
                    print(f"    Warning: {parsed_data['error']} for year {year} for plant {plant_name}")
                else:
                    df_year = parser.get_dataframe()
                    if not df_year.empty:
                        df_year['year'] = year
                        all_years_data.append(df_year)
                    else:
                        print(f"    Warning: No valid year data rows for year {year} for plant {plant_name}")
            else:
                print(f"    No data for year {year} for plant {plant_name}")

        if all_years_data:
            # Concatenate all yearly DataFrames into one
            df = pd.concat(all_years_data, ignore_index=True)
            csv_path = os.path.join(export_dir, f"{plant_name}_{plant_id}_year_comparison_2011_2018.csv")
            df.to_csv(csv_path, index=False)
            print(f"  Exported year comparison data to {csv_path}")
        else:
            print(f"  No year comparison data collected for plant {plant_name}")

        # Comment out the rest of the original loop
        #     if all_years_data:
        #         # Concatenate all yearly DataFrames into one
        #         df = pd.concat(all_years_data, ignore_index=True)
        #         csv_path = os.path.join(export_dir, f"{plant_name}_{plant_id}_year_comparison_2011_2018.csv")
        #         df.to_csv(csv_path, index=False)
        #         print(f"  Exported year comparison data to {csv_path}")
        #     else:
        #         print(f"  No year comparison data collected for plant {plant_name}")

    print("Data collection and export completed.")

if __name__ == "__main__":
    main()
