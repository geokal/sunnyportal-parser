The `main.py` script contains the logic for logging into SunnyPortal, retrieving the plant list, and attempting to fetch year comparison data for each plant. The issue lies in the `get_year_comparison_data` method of the `SunnyPortalAPI` class, which is failing to navigate to the YearComparison page.

To resolve this, we need to inspect the `get_year_comparison_data` method in `api.py` to understand how the navigation is being handled. Specifically, we need to check if the navigation to the YearComparison page is being performed correctly and if any errors are being handled appropriately.

Workflow:

INFO - Trying to establish plant context with working plant: c9dda5db-25a7-4fea-94a6-a564091e5f7b
INFO - Working plant Dashboard result: https://www.sunnyportal.com/FixedPages/Dashboard.aspx?plant=c9dda5db-25a7-4fea-94a6-a564091e5f7b
INFO - Successfully reached working plant Dashboard - context established
INFO - Now navigating to target plant Dashboard: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
INFO - Target plant Dashboard result: https://www.sunnyportal.com/FixedPages/Dashboard.aspx?plant=4cbc0e79-03ee-4e08-ad1c-c82e07128c00
INFO - Successfully reached target plant Dashboard
INFO - Navigating to YearComparison from plant page: https://www.sunnyportal.com/FixedPages/YearComparison.aspx
INFO - YearComparison page loaded: https://www.sunnyportal.com/FixedPages/YearComparison.aspx
INFO - Found Total yield [MWh] label and data table on YearComparison page



ased on my analysis of the code, here's a detailed explanation of the issue with the `get_year_comparison_data` method and the expected behavior:

## Current Implementation Analysis

The `get_year_comparison_data` method in `sunnyportal_parser/api.py` uses Playwright (a browser automation tool) to handle the navigation, as direct HTTP requests to the YearComparison page appear to require full browser session context due to ASP.NET postback authentication.

### Key Navigation Steps:

1. __Cookie Transfer__: Loads authentication cookies from the requests Session into a Playwright browser context
2. __Session Establishment__: Navigates to the Plants page to establish full session context
3. __Context Building__: First navigates to a "working plant" (hardcoded as `c9dda5db-25a7-4fea-94a6-a564091e5f7b`) Dashboard to establish ASP.NET state
4. __Target Navigation__: Then navigates to the target plant's Dashboard.aspx
5. __YearComparison Navigation__: Finally navigates to the YearComparison.aspx page
6. __Year Selection__: If a year is specified, selects it from a dropdown and waits for data reload
7. __Data Waiting__: Waits for specific UI elements indicating the page has loaded
8. __Content Return__: Returns the full page HTML content for parsing

### Calling Context (from main.py):

The method is called in a loop for years 2011-2018:

```python
year_html = api.get_year_comparison_data(plant_id, year=year)
if year_html:
    parser = SunnyPortalYearComparisonParser(html_content)
    parsed_data = parser.parse_year_comparison_data()
```

## Potential Navigation Issues

1. __Authentication Failures__:

   - Cookie transfer issues (domain mismatch, httpOnly flags)
   - Session timeout or invalidation during navigation
   - SMA ID login redirects that aren't properly handled

2. __Selector Timeouts__:

   - The method waits for selectors like:

     - `table#DataTableComparison`
     - `span#ctl00_ContentPlaceHolder1_UserControlShowYearComparison1_ChannelLabel`

   - These may not exist if page structure changes or data is empty

3. __Navigation Redirects__:

   - Plants/Dashboard pages may redirect to login if authentication is lost
   - ASP.NET forms may require specific postback handling

4. __Plant Context Issues__:

   - The hardcoded "working plant" might not be accessible to all users
   - Target plant navigation may fail if plant ID is invalid or plant has no data

5. __Year Selection Problems__:

   - Dropdown selection followed by change event may not trigger data reload properly
   - Wait for data reload after year change might timeout

## Expected Behavior

When working correctly, the method should:

1. Successfully maintain authentication through all navigation steps
2. Navigate to YearComparison.aspx as shown in your workflow logs
3. Wait for the table to load with data
4. If year selection is needed, update the dropdown and reload data
5. Return valid HTML containing the `DataTableComparison` table

## Table Parsing with parse_table.py

The `sunnyportal_parser/parse_table.py` script provides a simple way to extract data from the saved HTML:

- Reads the YearComparison.aspx file (saved during successful navigation)
- Uses BeautifulSoup to find `table#DataTableComparison`
- Extracts headers from `th` elements and row data from `td` elements
- Prints headers and rows for manual inspection or further processing

## Recommendations for Debugging/Fixing

1. __Add More Logging__: Log each navigation step and selector waiting
2. __Handle Timeouts Gracefully__: Increase timeout values or add retries
3. __Verify Plant Access__: Check if target plant exists and has data
4. __Fallback Logic__: If year-specific data fails, try without year parameter
5. __Update Selectors__: Verify current ASP.NET control IDs are still valid

The workflow you described manually matches the automated approach, but race conditions, timeouts, or dynamic page changes could cause intermittent failures.


PS. After you land on the /Plants i would manually click on of the six plants found in the list json_data the then i would land in "https://www.sunnyportal.com/FixedPages/Dashboard.aspx " for this plant . Then i would have to click to "Annual Comparison" from the list on the left and land on the /FixedPages/YearComparison.aspx page. In this page there is a table with the "Total yield" from 2010 till 2025 which we can parse , if i want the "Specific Yield" i have to click to the "Specific PV System Yield" tab, the goal is this page parse the table : <table id="DataTableComparison" style="border-collapse:separate;">


3) To parse the table from the 'YearComparison.aspx' file, we need to extract the data into a structured format. Given the complexity of the HTML content, we can use a script to parse the table and convert it into a more usable format, such as CSV or JSON.

4) If we navigate to /FixedPages/YearComparison.aspx for the selected plant we can you the sunnyportal_parser/parse_table.py to parse the table




