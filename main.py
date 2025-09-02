import os
import pandas as pd
from sunnyportal_parser.api import SunnyPortalAPI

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

    for plant in plants:
        plant_id = plant['id']
        plant_name = plant['name'].replace(" ", "_").replace("/", "_")
        print(f"Processing plant: {plant_name} (ID: {plant_id})")

        all_years_data = []

        for year in range(start_year, end_year + 1):
            print(f"  Fetching year comparison data for year {year}...")
            year_data = api.get_year_comparison_data(plant_id, year=year)
            if year_data:
                # The year_data is expected to be a dict with parsed data, not a list
                # We will store it with year info
                year_data['year'] = year
                # Convert to DataFrame using parser's get_dataframe method if available
                if hasattr(year_data, 'get_dataframe'):
                    df_year = year_data.get_dataframe()
                    df_year['year'] = year
                    all_years_data.append(df_year)
                elif isinstance(year_data, dict) and 'year_data' in year_data:
                    # Convert parsed dict to DataFrame
                    from pandas import DataFrame
                    rows = []
                    for y, ydata in year_data['year_data'].items():
                        if isinstance(y, int) and 'monthly_data' in ydata and 'total' in ydata:
                            row = {'Year': y}
                            row.update(ydata['monthly_data'])
                            row['Total'] = ydata['total']
                            rows.append(row)
                    if rows:
                        df_year = DataFrame(rows)
                        df_year['year'] = year
                        all_years_data.append(df_year)
                    else:
                        print(f"    Warning: No valid year data rows for year {year} for plant {plant_name}")
                else:
                    all_years_data.append(year_data)
            else:
                print(f"    No data for year {year} for plant {plant_name}")

        if all_years_data:
            # Convert to DataFrame and export to CSV
            df = pd.DataFrame(all_years_data)
            csv_path = os.path.join(export_dir, f"{plant_name}_{plant_id}_year_comparison_2011_2018.csv")
            df.to_csv(csv_path, index=False)
            print(f"  Exported year comparison data to {csv_path}")
        else:
            print(f"  No year comparison data collected for plant {plant_name}")

    print("Data collection and export completed.")

if __name__ == "__main__":
    main()
