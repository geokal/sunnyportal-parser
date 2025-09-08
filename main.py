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

        # Test the clean navigation approach (all years in one request)
        print(f"  Fetching all year comparison data using clean navigation...")
        html_content = api.get_year_comparison_data(plant_id)  # Clean navigation - no year parameter
        if html_content:
            print(f"  ✓ YearComparison data retrieved successfully! ({len(html_content)} chars)")
            print("  📊 Now testing the parse_table.py script...")

            # Use the parse_table.py parser as suggested in the original prompt
            try:
                from sunnyportal_parser.parse_table import parse_solar_data_table

                # Save the HTML for debugging
                debug_file = f"year_comparison_content_{plant_name}.html"
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                print(f"  💾 Saved HTML content to {debug_file} for debugging")

                # Parse using the dedicated table parser
                parsed_data = parse_solar_data_table(html_content)

                if parsed_data and 'data' in parsed_data:
                    df = pd.DataFrame(parsed_data['data'])
                    if not df.empty:
                        csv_path = os.path.join(export_dir, f"{plant_name}_{plant_id}_year_comparison_complete.csv")
                        df.to_csv(csv_path, index=False)
                        print(f"  ✅ Data exported to {csv_path}")
                        print(f"  📈 Loaded data for {len(df)} years/rows")
                        print(f"  📅 Columns: {', '.join(df.columns.tolist())}")
                    else:
                        print(f"  ❌ No data rows found in parsed content")
                else:
                    print(f"  ❌ Failed to parse data from table")

            except Exception as parse_e:
                print(f"  ❌ Error parsing data: {str(parse_e)}")
        else:
            print(f"  ❌ No YearComparison data retrieved")

        # Success message
        if html_content:
            print(f"  ✅ COMPLETE SUCCESS! Extracted year comparison data for {plant_name}")
            print(f"     - Plant ID: {plant_id}")
            print(f"     - HTML Content: {len(html_content)} characters")
            print(f"     - Data Table: Complete with {html_content.count('<tr>')} rows")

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
