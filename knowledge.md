# SunnyPortal Parser - Project Knowledge

## Project Overview

**Purpose**: Advanced Python automation tool for extracting solar energy data from SMA Sunny Portal

**Mission**: Automate authentication, data extraction, and parsing of solar energy systems data from SMA Sunny Portal with enterprise-grade reliability.

## Core Architecture

### Main Components

- **`SunnyPortalAPI`** - Main API class with multi-auth methods and plant management
- **`SunnyPortalTableParser`** - Enhanced HTML table parsing with DataFrame conversion
- **`YearComparisonData`** - Structured data class for yearly/monthly solar data
- **`main.py`** - Entry point with demo functionality and API examples

### Data Types Supported

1. **Total Energy Yield** - Overall energy production (MWh)
2. **Specific PV System Yield** - Normalized per kWp capacity (kWp/kW)

## Key Features

### Authentication
- Multiple auth methods: Interactive browser, cookie persistence, HTTP sessions
- SMA ID Keycloak integration with automatic redirect handling
- Session validation with automatic retry logic

### Data Extraction
- **16-year comprehensive coverage** (2010-2025)
- Both Total and Specific yield types simultaneously
- Automatic table parsing from `DataTableComparison` HTML tables
- Multi-method extraction: HTTP requests + browser automation fallback

### Output & Processing
- Automatic CSV export with timestamp-based filenames
- Grand total calculations and data integrity validation
- Monthly breakouts (Jan-Dec + Annual totals)
- Structured data objects with `YearComparisonData` class

## Technical Stack

### Dependencies
- **pandas** - Data manipulation and CSV export
- **beautifulsoup4** - HTML parsing and table extraction
- **requests** - HTTP client for API interactions
- **playwright** - Browser automation for login and data extraction

### Python Requirements
- **Python 3.9+** minimum
- Virtual environment recommended

## Development Guidelines

### Installation Protocol
1. Clone repository
2. Create virtual environment (recommended)
3. Install requirements: `pip install -r requirements.txt`
4. Install Playwright browsers: `playwright install chromium`
5. Set credentials via environment variables

### Environment Variables
```bash
SUNNYPORTAL_USERNAME="your_sma_username"
SUNNYPORTAL_PASSWORD="your_sma_password"
LOG_LEVEL="INFO"  # Optional: DEBUG, INFO, WARNING, ERROR
```

### Project Structure
```
sunnyportal_parser/     # Core package
├── api.py              # Enhanced SunnyPortalAPI class
├── parse_table.py      # New table parser with YearComparisonData
├── year_comparison_parser.py  # Legacy parser
└── analysis_tool_parser.py    # Analysis tools

exports/               # Auto-created output directory
main.py               # Enhanced entry point with demos
cleanup_script.py     # Utility for cleaning debug files
```

## Workflow & Usage Patterns

### Standard Flow
1. Initialize `SunnyPortalAPI` with credentials
2. Login with automatic fallback methods
3. Get plant list and verify access
4. Extract year comparison data with auto-parsing
5. Process both 'total' and 'specific' data types
6. Auto-export to CSV with timestamps

### Debug Files Created
- `year_comparison_raw_*` - Raw HTML extracts
- `browser_year_comparison_*` - Browser-specific captures
- `*debug*.html` - Debug HTML saves
- `cookies_auth.json` - Authenticated session cookies
- `api_demo_*` - API demonstration outputs

## Best Practices

### Code Style
- Preserve existing code behavior and comments
- Use environment variables for credentials
- Auto-create export directories
- Comprehensive error handling with fallbacks

### Data Handling
- Always validate plant access before extraction
- Use structured data classes (`YearComparisonData`)
- Export both raw and processed data
- Include timestamps for reproducibility

### Authentication
- Cookie persistence for faster subsequent runs
- Multiple fallback methods (HTTP → Browser)
- Session validation before data extraction

## Common Issues & Solutions

### Authentication
- Clear cookies files for fresh login
- Verify SMA Sunny Portal credentials
- Interactive mode may require browser interaction

### Data Extraction
- Check plant access permissions
- Wait for asynchronous table loading
- Use debug HTML files for troubleshooting

### Parser Errors
- Ensure all dependencies installed
- Playwright browsers ready: `playwright install chromium`
- Python 3.9+ minimum requirement

## Output Formats

### CSV Structure
```csv
Year,Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec,Total
2010,45.2,67.8,123.5,156.8,189.2,198.4,201.6,178.9,143.5,98.4,52.1,35.7,1490.1
```

### Data Object Structure
- `data_type`: 'total' or 'specific'
- `parsed_data`: Dict[year -> Dict[month -> value]]
- `grand_total`: Sum across all years
- `unit`: MWh, kWp, etc.
- `extraction_timestamp`: When data was extracted

## Package Management

### Standard Installation
```bash
pip install -r requirements.txt
playwright install chromium
```

### Alternative with uv (faster)
```bash
uv venv --python 3.11
uv pip install -r requirements.txt
uv run python -m playwright install chromium
```

## Important Notes

- **16-year data coverage** (2010-2025) - full historical range
- **Both yield types** supported in single API call
- **Automatic fallback** from HTTP to browser automation
- **Enterprise-grade reliability** with comprehensive error handling
- **Debug-friendly** with extensive logging and file outputs