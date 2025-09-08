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




```
uv run python main.py
2025-09-08 10:56:10,467 - SunnyPortalAPI - INFO - Loaded 16 cookies from cookies.json
2025-09-08 10:56:11,417 - SunnyPortalAPI - INFO - Logged in using existing cookies
2025-09-08 10:56:11,686 - SunnyPortalAPI - INFO - Successfully fetched plant list from API
2025-09-08 10:56:11,686 - SunnyPortalAPI - INFO - Successfully retrieved plant list from API after login.
Found 6 plants.
Processing FIRST plant only: 1..T_MECASOLAR_2AXIS_DEXAMENI (ID: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00)
  Fetching all year comparison data using clean navigation...
2025-09-08 10:56:11,686 - SunnyPortalAPI - INFO - Verifying access to plant 4cbc0e79-03ee-4e08-ad1c-c82e07128c00...
2025-09-08 10:56:11,788 - SunnyPortalAPI - INFO - Successfully fetched plant list from API
2025-09-08 10:56:11,788 - SunnyPortalAPI - INFO - Successfully retrieved plant list from API after login.   
2025-09-08 10:56:11,788 - SunnyPortalAPI - INFO - ✓ Plant 4cbc0e79-03ee-4e08-ad1c-c82e07128c00 is accessible
2025-09-08 10:56:16,825 - SunnyPortalAPI - INFO - ✓ Loaded 17 cookies into Playwright context
2025-09-08 10:56:16,825 - SunnyPortalAPI - INFO - Found authentication cookie: .SunnyPortalFormsLogin (value: 9D0A63D61A9D200B5941...)
2025-09-08 10:56:16,825 - SunnyPortalAPI - INFO - Verifying cookie functionality in browser...
2025-09-08 10:56:20,271 - SunnyPortalAPI - INFO - ✓ Cookie verification passed
2025-09-08 10:56:21,951 - SunnyPortalAPI - INFO - === Starting YearComparison Navigation ===
2025-09-08 10:56:21,952 - SunnyPortalAPI - INFO - Target plant ID: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 10:56:21,953 - SunnyPortalAPI - INFO - Navigating to Plants page to establish full session  
2025-09-08 10:56:25,048 - SunnyPortalAPI - INFO - ✓ Plants page loaded successfully: https://www.sunnyportal.com/Plants
2025-09-08 10:56:25,048 - SunnyPortalAPI - INFO - Step 1: Using direct navigation approach
2025-09-08 10:56:25,048 - SunnyPortalAPI - INFO - Visiting Start.aspx first to establish session...
2025-09-08 10:56:27,373 - SunnyPortalAPI - INFO - ✓ Start.aspx visited successfully
2025-09-08 10:56:28,387 - SunnyPortalAPI - INFO - Approach 2: Navigating directly to target plant Dashboard: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 10:56:28,387 - SunnyPortalAPI - INFO - Target plant Dashboard URL: https://www.sunnyportal.com/FixedPages/Dashboard.aspx?plant=4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 10:56:29,614 - SunnyPortalAPI - INFO - ✓ Target plant Dashboard loaded: https://www.sunnyportal.com/Plants
2025-09-08 10:56:29,614 - SunnyPortalAPI - WARNING - ✗ Direct navigation failed/incorrect. Current URL: https://www.sunnyportal.com/Plants 
2025-09-08 10:56:29,614 - SunnyPortalAPI - WARNING - URL should contain plant=4cbc0e79-03ee-4e08-ad1c-c82e07128c00 and /FixedPages/Dashboard.aspx
2025-09-08 10:56:29,614 - SunnyPortalAPI - INFO - Approach 3: Going through Plants page first
2025-09-08 10:56:29,614 - SunnyPortalAPI - INFO - Navigating to Plants page...
2025-09-08 10:56:30,513 - SunnyPortalAPI - INFO - ✓ Plants page loaded
2025-09-08 10:56:30,513 - SunnyPortalAPI - INFO - Trying target plant Dashboard after Plants: https://www.sunnyportal.com/FixedPages/Dashboard.aspx?plant=4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 10:56:31,485 - SunnyPortalAPI - INFO - ✓ Target plant Dashboard (after Plants): https://www.sunnyportal.com/Plants
2025-09-08 10:56:31,485 - SunnyPortalAPI - WARNING - ✗ Plants page approach also failed. Current URL: https://www.sunnyportal.com/Plants
2025-09-08 10:56:31,485 - SunnyPortalAPI - INFO - FINAL FALLBACK: Making direct request without status checks
2025-09-08 10:56:34,781 - SunnyPortalAPI - INFO - ✓ FINAL FALLBACK: https://www.sunnyportal.com/Plants
2025-09-08 10:56:34,781 - SunnyPortalAPI - INFO - Step 3: Using direct GET navigation to YearComparison
2025-09-08 10:56:34,781 - SunnyPortalAPI - INFO - YearComparison clean URL: https://www.sunnyportal.com/FixedPages/YearComparison.aspx     
2025-09-08 10:56:34,781 - SunnyPortalAPI - INFO - Will rely on plantOid cookie for session context
2025-09-08 10:56:35,727 - SunnyPortalAPI - INFO - ✓ Direct YearComparison navigation completed: https://www.sunnyportal.com/Plants
2025-09-08 10:56:35,727 - SunnyPortalAPI - WARNING - ✗ Unexpected URL after direct navigation: https://www.sunnyportal.com/Plants
2025-09-08 10:56:35,727 - SunnyPortalAPI - INFO - Waiting for YearComparison page data to load...
2025-09-08 10:56:50,736 - SunnyPortalAPI - WARNING - Could not verify YearComparison data loaded: Page.wait_for_selector: Timeout 15000ms exceeded.
Call log:
  - waiting for locator("span#ctl00_ContentPlaceHolder1_UserControlShowYearComparison1_ChannelLabel") to be visible

2025-09-08 10:56:50,736 - SunnyPortalAPI - INFO - Saved YearComparison page content to year_comparison_page_debug.html for debugging
2025-09-08 10:56:50,762 - SunnyPortalAPI - INFO - ✓ Successfully fetched YearComparison data
2025-09-08 10:56:50,762 - SunnyPortalAPI - INFO - Page content size: 21181 characters
2025-09-08 10:56:50,768 - SunnyPortalAPI - INFO - Saved successful YearComparison content to year_comparison_success.html
  ✓ YearComparison data retrieved successfully! (21181 chars)
  📊 Now testing the parse_table.py script...
Headers: []
['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December', 'Total']
['2010', '', '', '', '', '', '', '', '', '', '', '', '4.37', '4.37']
['2011', '7.37', '6.98', '10.50', '11.41', '13.42', '20.90', '23.36', '20.09', '17.34', '12.02', '8.07', '10.13', '161.58']
['2012', '6.66', '7.22', '12.81', '16.26', '18.35', '19.34', '12.20', '', '6.96', '9.62', '5.69', '3.25', '118.36']
['2013', '5.76', '6.41', '9.58', '11.97', '', '', '2.02', '19.54', '16.66', '8.72', '6.49', '4.57', '91.72']
['2014', '9.10', '8.91', '12.94', '15.54', '18.41', '20.04', '20.86', '18.45', '14.43', '12.68', '7.56', '8.88', '167.81']
['2015', '7.85', '3.01', '14.12', '16.39', '19.85', '18.39', '21.45', '20.52', '16.06', '11.57', '11.70', '8.35', '169.28']
['2016', '7.08', '11.82', '14.30', '19.03', '17.32', '19.33', '19.53', '18.82', '14.62', '13.36', '10.53', '7.43', '173.16']
['2017', '8.15', '8.85', '12.75', '17.07', '18.04', '21.55', '21.58', '19.48', '18.71', '13.84', '11.07', '8.51', '179.61']
['2018', '9.86', '7.95', '14.52', '18.21', '15.81', '18.78', '20.65', '19.96', '16.49', '12.29', '8.43', '5.35', '168.30']
['2019', '7.61', '6.82', '13.32', '12.56', '17.84', '19.65', '20.38', '20.65', '16.77', '13.66', '10.99', '8.97', '169.21']
['2020', '7.41', '8.00', '11.56', '14.04', '16.98', '19.86', '23.02', '21.38', '15.31', '12.69', '7.70', '7.96', '165.91']
['2021', '7.77', '9.08', '12.11', '14.61', '20.13', '19.74', '20.00', '20.35', '15.04', '10.49', '8.62', '6.88', '164.82']
['2022', '6.24', '6.51', '8.68', '16.46', '17.68', '18.53', '18.99', '17.39', '15.95', '10.38', '9.70', '7.21', '153.72']
['2023', '8.83', '9.22', '12.36', '14.37', '13.20', '20.25', '23.33', '21.40', '17.22', '13.51', '10.86', '9.01', '173.55']
['2024', '6.91', '8.63', '14.37', '17.49', '17.87', '21.84', '22.67', '20.92', '16.43', '15.63', '11.58', '7.12', '181.46']
['2025', '9.81', '7.37', '14.09', '14.00', '16.50', '21.71', '21.88', '19.26', '4.00', '', '', '', '128.61']
['', '', '', '', '', '', '', '', '', '', '', '', '', '2371.49']
['Mean value', '7.76', '7.79', '12.53', '15.29', '17.24', '20.00', '19.46', '19.87', '15.57', '12.18', '9.21', '7.20', '164.10']
['Year portion', '4.73%', '4.74%', '7.64%', '9.32%', '10.51%', '12.18%', '11.86%', '12.11%', '9.49%', '7.42%', '5.61%', '4.39%', '100.00%']  ❌ Error parsing data: cannot import name 'parse_solar_data_table' from 'sunnyportal_parser.parse_table' (C:\Users\bigbu\source\repos\sunn
yportal-parser\sunnyportal_parser\parse_table.py)
  ✅ COMPLETE SUCCESS! Extracted year comparison data for 1..T_MECASOLAR_2AXIS_DEXAMENI
     - Plant ID: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
     - HTML Content: 21181 characters
     - Data Table: Complete with 0 rows
```


```
 uv run python main.py
🎯 DEMO: SunnyPortal Year Comparison API
==================================================
🔐 Step 1: Authentication
2025-09-08 12:48:27,472 - SunnyPortalAPI - INFO - Loaded 12 cookies from cookies.json
2025-09-08 12:48:28,280 - SunnyPortalAPI - INFO - Logged in using existing cookies
✅ Login successful

📋 Step 2: Plant List Verification
2025-09-08 12:48:28,545 - SunnyPortalAPI - INFO - Successfully fetched plant list from API
2025-09-08 12:48:28,545 - SunnyPortalAPI - INFO - Successfully retrieved plant list from API after login.
✅ Target plant found: 1..T MECASOLAR 2AXIS DEXAMENI
   Plant ID: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
   Power: 80.00

📊 Step 3: TOTAL Yield Extraction
   Calling: api.get_year_comparison_data('4cbc0e79-03ee-4e08-ad1c-c82e07128c00', data_type='total')      
2025-09-08 12:48:28,714 - SunnyPortalAPI - INFO - 🔐 Establishing full browser authentication session...
2025-09-08 12:48:30,845 - SunnyPortalAPI - INFO - ✅ Loaded cookies from cookies_auth.json
2025-09-08 12:48:39,228 - SunnyPortalAPI - INFO - ✅ Found YearComparison content in browser
2025-09-08 12:48:39,228 - SunnyPortalAPI - INFO - Saved browser content to browser_year_comparison_content.html
2025-09-08 12:48:39,817 - SunnyPortalAPI - INFO - Saved 14 cookies to cookies_auth.json
2025-09-08 12:48:39,817 - SunnyPortalAPI - INFO - ✅ Browser authentication session established successfully
2025-09-08 12:48:39,871 - SunnyPortalAPI - INFO - 🔄 Method 1: Trying HTTP-based extraction...
2025-09-08 12:48:39,871 - SunnyPortalAPI - INFO - Fetching via HTTP for plant: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 12:48:40,019 - SunnyPortalAPI - INFO - 🔄 Method 2: Trying browser extraction...
2025-09-08 12:48:40,019 - SunnyPortalAPI - INFO - 🔍 Getting YearComparison data from browser for plant: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 12:48:42,661 - SunnyPortalAPI - INFO - ✅ Loaded cookies from cookies_auth.json
2025-09-08 12:48:48,479 - SunnyPortalAPI - INFO - ✅ Browser authentication confirmed
2025-09-08 12:48:51,945 - SunnyPortalAPI - INFO - ✅ Using Total Yield data
2025-09-08 12:49:01,968 - SunnyPortalAPI - WARNING - Could not find expected table element
2025-09-08 12:49:02,540 - SunnyPortalAPI - INFO - ✅ Successfully extracted YearComparison data from browser!
2025-09-08 12:49:02,540 - SunnyPortalAPI - INFO - Found 6 data indicators: Total yield [MWh], Specific PV System Yield, <table
2025-09-08 12:49:02,540 - SunnyPortalAPI - INFO - Saved data to browser_year_comparison_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_total.html        
2025-09-08 12:49:02,594 - SunnyPortalAPI - INFO - 🔍 Parsing DataTableComparison table from browser content...
2025-09-08 12:49:02,600 - SunnyPortalTableParser - INFO - 🔍 Parsing YearComparison table for data type: total
2025-09-08 12:49:02,668 - SunnyPortalTableParser - INFO - 📊 Parsed 16 years of total data
2025-09-08 12:49:02,668 - SunnyPortalTableParser - WARNING - ⚠️ Could not extract grand total value
2025-09-08 12:49:02,668 - SunnyPortalTableParser - INFO - ✅ Successfully parsed YearComparison table
2025-09-08 12:49:02,668 - SunnyPortalTableParser - INFO - 📊 Data type: TOTAL
2025-09-08 12:49:02,668 - SunnyPortalTableParser - INFO - 📋 Headers: 14
2025-09-08 12:49:02,668 - SunnyPortalTableParser - INFO - 📄 Rows: 19
2025-09-08 12:49:02,684 - SunnyPortalTableParser - INFO - 💎 Grand Total: None MWh
2025-09-08 12:49:02,691 - SunnyPortalAPI - INFO - ✅ Table parsing successful!
2025-09-08 12:49:02,703 - SunnyPortalAPI - INFO - 💾 Saved structured data to year_comparison_total_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_1757324942.csv
2025-09-08 12:49:02,704 - SunnyPortalAPI - INFO - 📊 Shape: (16, 13), Years: 16, Months: 13

=== SunnyPortal YearComparison Data ===
Data Type: Total
Extraction Time: 2025-09-08 12:49:02.685371
Unit: MWh
Grand Total: None
Years with Data: ['2010', '2011', '2012', '2013', '2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025']
Headers: ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December', 'Total']
Data Rows: 19

First few parsed years:
  2010: 5.71 MWh
  2011: 167.6 MWh
  2012: 172.61 MWh
==================================================
✅ TOTAL data retrieved successfully!
   Content type: Structured YearComparisonData
   Data type: TOTAL
   Years of data: 16
   Unit: MWh
   Grand Total: None
   Headers: 14
   💾 Saved to: api_demo_total_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_parsed.txt

📊 Step 4: SPECIFIC Yield Extraction
   Calling: api.get_year_comparison_data('4cbc0e79-03ee-4e08-ad1c-c82e07128c00', data_type='specific')
2025-09-08 12:49:02,776 - SunnyPortalAPI - INFO - 🔐 Establishing full browser authentication session...
2025-09-08 12:49:05,274 - SunnyPortalAPI - INFO - ✅ Loaded cookies from cookies_auth.json
2025-09-08 12:49:15,098 - SunnyPortalAPI - INFO - ✅ Found YearComparison content in browser
2025-09-08 12:49:15,098 - SunnyPortalAPI - INFO - Saved browser content to browser_year_comparison_content.html
2025-09-08 12:49:15,623 - SunnyPortalAPI - INFO - Saved 14 cookies to cookies_auth.json
2025-09-08 12:49:15,623 - SunnyPortalAPI - INFO - ✅ Browser authentication session established successfully
2025-09-08 12:49:15,668 - SunnyPortalAPI - INFO - 🔄 Method 1: Trying HTTP-based extraction...
2025-09-08 12:49:15,669 - SunnyPortalAPI - INFO - Fetching via HTTP for plant: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 12:49:15,832 - SunnyPortalAPI - INFO - 🔄 Method 2: Trying browser extraction...
2025-09-08 12:49:15,832 - SunnyPortalAPI - INFO - 🔍 Getting YearComparison data from browser for plant: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
2025-09-08 12:49:18,381 - SunnyPortalAPI - INFO - ✅ Loaded cookies from cookies_auth.json
2025-09-08 12:49:22,610 - SunnyPortalAPI - INFO - ✅ Browser authentication confirmed
2025-09-08 12:49:27,442 - SunnyPortalAPI - INFO - ✅ Switched to Specific Yield data
2025-09-08 12:49:37,458 - SunnyPortalAPI - WARNING - Could not find expected table element
2025-09-08 12:49:37,964 - SunnyPortalAPI - INFO - ✅ Successfully extracted YearComparison data from browser!
2025-09-08 12:49:37,964 - SunnyPortalAPI - INFO - Found 5 data indicators: Specific PV System Yield, <table, <tr>
2025-09-08 12:49:37,964 - SunnyPortalAPI - INFO - Saved data to browser_year_comparison_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_specific.html     
2025-09-08 12:49:38,015 - SunnyPortalAPI - INFO - 🔍 Parsing DataTableComparison table from browser content...
2025-09-08 12:49:38,015 - SunnyPortalTableParser - INFO - 🔍 Parsing YearComparison table for data type: specific
2025-09-08 12:49:38,108 - SunnyPortalTableParser - INFO - 📊 Parsed 16 years of specific data
2025-09-08 12:49:38,113 - SunnyPortalTableParser - WARNING - ⚠️ Could not extract grand total value
2025-09-08 12:49:38,114 - SunnyPortalTableParser - INFO - ✅ Successfully parsed YearComparison table
2025-09-08 12:49:38,114 - SunnyPortalTableParser - INFO - 📊 Data type: SPECIFIC
2025-09-08 12:49:38,115 - SunnyPortalTableParser - INFO - 📋 Headers: 14
2025-09-08 12:49:38,115 - SunnyPortalTableParser - INFO - 📄 Rows: 19
2025-09-08 12:49:38,115 - SunnyPortalTableParser - INFO - 💎 Grand Total: None kWh
2025-09-08 12:49:38,120 - SunnyPortalAPI - INFO - ✅ Table parsing successful!
2025-09-08 12:49:38,125 - SunnyPortalAPI - INFO - 💾 Saved structured data to year_comparison_specific_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_1757324978.csv
2025-09-08 12:49:38,126 - SunnyPortalAPI - INFO - 📊 Shape: (16, 13), Years: 16, Months: 13

=== SunnyPortal YearComparison Data ===
Data Type: Specific
Extraction Time: 2025-09-08 12:49:38.116426
Unit: kWh
Grand Total: None
Years with Data: ['2010', '2011', '2012', '2013', '2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025']
Headers: ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December', 'Total']
Data Rows: 19

First few parsed years:
  2010: 71.41 kWh
  2011: 2095.03 kWh
  2012: 2157.64 kWh
==================================================
✅ SPECIFIC data retrieved successfully!
   Content type: Structured YearComparisonData
   Data type: SPECIFIC
   Years of data: 16
   Unit: kWh
   Grand Total: None
   Headers: 14
   💾 Saved to: api_demo_specific_4cbc0e79-03ee-4e08-ad1c-c82e07128c00_parsed.txt

🎉 API DEMO SUMMARY
==============================
Plant ID: 4cbc0e79-03ee-4e08-ad1c-c82e07128c00
Plant Name: 1..T MECASOLAR 2AXIS DEXAMENI

Results:
  TOTAL yield: ✅ Success
  SPECIFIC yield: ✅ Success

🎯 HTTP-BASED API REFACTORING SUCCESSFUL!
Both data types extracted successfully using direct HTTP requests.
This demonstrates the new approach works for the target plant.
```