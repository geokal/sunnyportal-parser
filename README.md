# Sunny Portal Parser

A Python-based tool for parsing and extracting data from Sunny Portal, a web platform for monitoring solar energy systems. This project automates the process of logging into Sunny Portal, retrieving plant information, and exporting year comparison data to CSV files.

## Features

- Automated login to Sunny Portal using provided credentials
- Retrieval of plant lists and associated data
- Parsing of year comparison data for specified date ranges
- Export of parsed data to CSV format for further analysis

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/geokal/sunnyportal-parser.git
   cd sunnyportal-parser
   ```
re
2. (Optional) Create a virtual environment:
   ```bash
   python -m venv venv
   ```
   Activate it:
   - On Windows: `venv\Scripts\activate`
   - On Unix/macOS: `source venv/bin/activate`

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Install Playwright:
   ```bash
   pip install playwright chromium
   ```

5. Run the main script:
   ```bash
   python main.py
   ```
   (Ensure your Sunny Portal credentials are set as environment variables; see Usage section for details)

## Getting Started with uv

If you prefer using `uv` for dependency management:

Note: `uv init` and `uv venv` are separate commands that cannot be combined into a single command. Run them sequentially as needed.

1. (Optional) Initialize the project with uv (if starting fresh):
   ```bash
   uv init
   ```

2. Create a virtual environment with a specific Python version (replace `3.11` with your desired version):
   ```bash
   uv venv --python 3.11
   ```

3. Activate the virtual environment:
   - On Unix/macOS: `source .venv/bin/activate`
   - On Windows: `.venv\Scripts\activate`

4. Install requirements:
   ```bash
   uv pip install -r requirements.txt
   ```

5. Install Playwright browsers:
   ```bash
   uv run python -m playwright install chromium  # Install only Chromium for faster setup
   # Or install all browsers: uv run python -m playwright install
   ```

## Usage

1. Set your Sunny Portal credentials as environment variables:
   ```bash
   export SUNNYPORTAL_USERNAME="your_username"
   export SUNNYPORTAL_PASSWORD="your_password"
   ```
   On Windows, use `set` instead of `export`.

2. Run the main script:
   - If using uv and a virtual environment:
     ```bash
     uv run main.py
     ```
   - Otherwise, ensure your virtual environment is activated and run:
     ```bash
     python main.py
     ```

The script will:
- Log into Sunny Portal
- Retrieve the list of plants associated with your account
- Fetch year comparison data for each plant from 2011 to 2018
- Export the data to CSV files in the `exports/` directory

## Project Structure

- `main.py`: Main entry point script
- `sunnyportal_parser/`: Package containing core parsing modules
  - `__init__.py`: Package initialization
  - `api.py`: Sunny Portal API interaction module
  - `analysis_tool_parser.py`: Parser for analysis tool data
  - `year_comparison_parser.py`: Parser for year comparison data
- `requirements.txt`: Python dependencies
- `exports/`: Directory where CSV exports are saved (created automatically)

## Dependencies

- pandas: Data manipulation and CSV export
- beautifulsoup4: HTML parsing
- requests: HTTP requests
- playwright: Browser automation for web scraping

## Notes

- Ensure your Sunny Portal account has access to the plants you want to parse
- The current implementation fetches data for years 2011-2018; modify the script if you need different date ranges
- Exported CSV files are saved in the `exports/` directory
