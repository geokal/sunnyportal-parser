# 🌞 SunnyPortal Parser

**Advanced Python automation tool for extracting solar energy data from SMA Sunny Portal**

A comprehensive Python-based solution that automates authentication, data extraction, and parsing of solar energy systems data from SMA Sunny Portal. Extracts complete yield data (2010-2025) with automatic table parsing, CSV export, and support for both Total Energy and Specific PV System yields.

## ✨ Features

### 🔐 **Authentication & Login**
- **Multiple authentication methods**: Interactive browser login, cookie persistence, HTTP sessions
- **SMA ID Keycloak integration** with automatic redirect handling
- **Cookie persistence** for seamless re-authentication
- **Session validation** with automatic retry logic

### 🌐 **Data Extraction**
- **16-year comprehensive data** (2010-2025) - all available historical data
- **Dual data types**: Total Energy Yield (MWh) + Specific PV System Yield (kWp/kW)
- **Automatic table parsing** from `DataTableComparison` HTML tables
- **Multi-method extraction**: HTTP requests + browser automation fallback
- **Structured data objects** with `YearComparisonData` class

### 📊 **Data Processing**
- **Intelligent table parsing** with BeautifulSoup4 and regex patterns
- **Grand total calculations** and data integrity validation
- **Monthly breakouts** for detailed analysis (Jan-Dec + Annual totals)
- **Automatic CSV export** with timestamp-based filenames
- **Debug HTML saves** for troubleshooting

### 🛠️ **API & SDK**
- **New `SunnyPortalAPI` class** with comprehensive methods
- **`SunnyPortalTableParser`** for advanced HTML table extraction
- **Structured output** with DataFrames and custom data classes
- **Comprehensive logging** with configurable log levels
- **Error handling** with multiple fallback strategies

### 🎯 **Workflow Automation**
- **Plant context establishment** with validation
- **Parallel data extraction** for multiple plants
- **Automatic directory creation** for organized exports
- **Progress tracking** and detailed console output

## 🚀 Installation

### **Prerequisites**
- Python 3.9+ recommended
- Windows, macOS, or Linux
- Sunny Portal account credentials

### **Basic Installation**

1. **Clone the repository:**
   ```bash
   git clone https://github.com/geokal/sunnyportal-parser.git
   cd sunnyportal-parser
   ```

2. **(Optional) Create virtual environment:**
   ```bash
   python -m venv venv

   # Activate virtual environment:
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright browsers:**
   ```bash
   playwright install chromium
   # Or install all browsers: playwright install
   ```

### **Installation with uv (Alternative)**

For faster dependency management with `uv`:

```bash
# Clone repository
git clone https://github.com/geokal/sunnyportal-parser.git
cd sunnyportal-parser

# Create virtual environment with specific Python version
uv venv --python 3.11

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install requirements
uv pip install -r requirements.txt

# Install Playwright browsers
uv run python -m playwright install chromium
```

### **Quick Setup (Windows/macOS/Linux)**
```bash
# One-command setup (after cloning):
pip install -r requirements.txt && playwright install chromium

# Set credentials:
export SUNNYPORTAL_USERNAME="your_username"
export SUNNYPORTAL_PASSWORD="your_password"
```

## ⚡ Quick Start

```bash
# Set credentials (replace with actual values):
export SUNNYPORTAL_USERNAME="your_sma_username"
export SUNNYPORTAL_PASSWORD="your_sma_password"

# Run the enhanced parser:
python main.py
```

**Expected Output:**
- ✅ Browser-automated login to SMA Sunny Portal
- ✅ Plant list extraction with IDs and metadata
- ✅ 16-year yield data extraction (2010-2025) for each plant
- ✅ Automatic CSV export with timestamp files
- ✅ Both Total Energy and Specific PV System yields
- ✅ Structured logging and progress tracking

## 📚 Usage Guide

### **Basic API Usage**

The enhanced parser now includes multiple operation modes:

```python
from sunnyportal_parser.api import SunnyPortalAPI
from sunnyportal_parser.parse_table import SunnyPortalTableParser, YearComparisonData

# Initialize API
api = SunnyPortalAPI(username="your_username", password="your_password")

# Login with automatic fallback methods
if api.login():
    print("✅ Successfully authenticated to Sunny Portal")

    # Get all plants
    plants = api.get_plant_list()
    print(f"Found {len(plants)} plants")

    # Extract yield data for first plant
    if plants:
        plant_id = plants[0]['id']
        plant_name = plants[0]['name']

        # Get year comparison data with automatic parsing & CSV export
        result = api.get_year_comparison_data(
            plant_id=plant_id,
            data_type='total',  # or 'specific'
            parse_table=True,   # Auto-parse table data
            save_csv=True       # Auto-save to CSV
        )

        if isinstance(result, YearComparisonData):
            print(f"✅ Extracted {len(result.parsed_data)} years of data")
            print(f"   Grand Total: {result.grand_total} {result.unit}")
            print(f"   Unit: {result.unit}")
```

### **Advanced Usage**

```python
# Use the table parser directly for custom HTML
parser = SunnyPortalTableParser()
html_content = "<html>...table content...</html>"

result = parser.parse_year_comparison_table(html_content, data_type='total')
if result:
    # Convert to pandas DataFrame
    df = parser.convert_to_dataframe(result)

    # Print comprehensive summary
    parser.print_summary(result)
```

## 📁 Project Structure

```
sunnyportal-parser/
├── main.py                           # Enhanced main script with demo functionality
├── cleanup_script.py                 # Utility for cleaning debug files
├── requirements.txt                  # Python dependencies
├── README.md                         # This documentation
├── sunnyportal_parser/               # Core package
│   ├── __init__.py                   # Package exports (main classes)
│   ├── api.py                        # Enhanced SunnyPortalAPI class
│   ├── parse_table.py                # New table parser with YearComparisonData
│   ├── year_comparison_parser.py     # Legacy year comparison parser
│   └── analysis_tool_parser.py       # Analysis tool parser
├── exports/                          # Output directory (auto-created)
│   └── *.csv                         # Auto-generated CSV files with timestamps
└── pyproject.toml                    # Python project configuration
```

### **Core Components:**

| Component | Description | Key Features |
|-----------|-------------|--------------|
| **`main.py`** | Enhanced entry point | Demo functions, API examples |
| **`SunnyPortalAPI`** | Main API class | Multi-auth methods, plant management |
| **`SunnyPortalTableParser`** | Table parser | DataTableComparison parsing, DataFrame conversion |
| **`YearComparisonData`** | Data structure | Structured yearly/monthly data |

### **Directory Details:**
- **`sunnyportal_parser/`** - Core parsing package
  - All parsing logic, API interactions, and data structures
  - `parse_table.py` - New enhanced table parsing with DF conversion
- **`exports/`** - Generated data files
  - Timestamped CSV exports
  - Automatic directory creation
- **Project config** - `pyproject.toml`, `requirements.txt`

## 📦 Dependencies & Requirements

### **Core Dependencies**
- **pandas** - Data manipulation and CSV export
- **beautifulsoup4** - HTML parsing and table extraction
- **requests** - HTTP client for API interactions
- **playwright** - Browser automation for login and data extraction

### **System Requirements**
- **Python 3.9+**
- **Sunny Portal SMA ID account** with active plants
- **Internet connection** for API access
- **Browser** (Chromium via Playwright, auto-installed)

### **Optional Dependencies**
- **uv** - Fast Python project and dependency manager
- **Virtual environment** - Recommended for dependency isolation

## ⚙️ Configuration

### **Environment Variables**

```bash
# Required: Your SMA Sunny Portal credentials
export SUNNYPORTAL_USERNAME="your_sma_username"
export SUNNYPORTAL_PASSWORD="your_sma_password"

# Optional: Configure logging level
export LOG_LEVEL="INFO"  # DEBUG, INFO, WARNING, ERROR
```

### **Data Types Available**

| Data Type | Description | Unit | Use Case |
|-----------|-------------|------|----------|
| **`total`** | Total Energy Yield | MWh | Overall energy production |
| **`specific`** | Specific PV System Yield | kWp/kW | Normalized per kWp capacity |

## 📋 API Reference

### **SunnyPortalAPI Methods**

```python
from sunnyportal_parser.api import SunnyPortalAPI

api = SunnyPortalAPI(username, password)

# Authentication
api.login()                    # Multi-method authentication
api.load_cookies()            # Load from file
api.save_cookies()            # Save to file

# Plant Management
api.get_plant_list()          # Get all accessible plants
api.verify_plant_access(id)   # Check plant permissions

# Data Extraction
api.get_year_comparison_data(
    plant_id,                # Plant identifier
    data_type='total',       # 'total' or 'specific'
    parse_table=True,        # Auto-parse HTML table
    save_csv=True           # Auto-export to CSV
)

# Other Methods
api.get_plant_profile(id)     # Plant metadata
api.get_dashboard_data(id)    # Current status
api.logout()                  # Clean logout
```

### **YearComparisonData Structure**

```python
@dataclass
class YearComparisonData:
    data_type: str                              # 'total' or 'specific'
    headers: List[str]                          # Table headers
    rows: List[List[str]]                       # Raw table rows
    parsed_data: Dict[str, Dict[int, float]]    # year -> month/values
    grand_total: Optional[float]                 # Total across all years
    unit: str                                   # Unit (MWh, kWp, etc.)
    extraction_timestamp: datetime              # When extracted
    raw_table_html: str                         # Original HTML
```

## 🚨 Troubleshooting

### **Common Issues and Solutions**

**Authentication Failures:**
- ✅ **Verify credentials** - Check SMA Sunny Portal login
- ✅ **Clear cookies** - Delete `cookies.*.json` files for fresh login
- ✅ **Interactive mode** - May require browser interaction

**Data Extraction Issues:**
- ✅ **Check plant access** - Ensure account has permissions
- ✅ **Wait for table load** - Data may load asynchronously
- ✅ **Validate HTML structure** - Debug files saved in project root

**Parser Errors:**
- ✅ **Dependencies installed** - Run `pip install -r requirements.txt`
- ✅ **Browser ready** - Run `playwright install chromium`
- ✅ **Python version** - Minimum 3.9 required

### **Debug Files**

The parser creates debug files for troubleshooting:
```
year_comparison_raw_*         # Raw HTML extracts
browser_year_comparison_*     # Browser-specific captures
*debug*.html                 # Debug HTML saves
cookies_auth.json           # Authenticated session cookies
```

## 📊 Output Examples

### **CSV Export Format**
```csv
Year,Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec,Total
2010,45.2,67.8,123.5,156.8,189.2,198.4,201.6,178.9,143.5,98.4,52.1,35.7,1490.1
2011,67.1,89.3,167.8,201.4,234.8,245.6,248.9,222.3,179.8,145.6,88.9,62.4,1954.7
```

### **Structured Data Summary**
```
=== SunnyPortal YearComparison Data ===
Data Type: Total Energy
Extraction Time: 2025-09-08 13:15:00
Grand Total: 2371.49 MWh
Years with Data: ['2010', '2011', '2012', '2013', ..., '2024', '2025']
Unit: MWh
Data Rows: 16
```

## 🔧 Advanced Usage

### **Custom Table Parsing**
```python
from sunnyportal_parser.parse_table import SunnyPortalTableParser

parser = SunnyPortalTableParser()
result = parser.parse_year_comparison_table(your_html_content, 'total')

if result:
    df = parser.convert_to_dataframe(result)
    parser.print_summary(result)
```

### **API Integration**
```python
# Production usage example
api = SunnyPortalAPI(username, password)

if api.login():
    plants = api.get_plant_list()

    for plant in plants[:3]:  # Process first 3 plants
        data = api.get_year_comparison_data(
            plant['id'],
            data_type='total',
            parse_table=True,
            save_csv=True
        )
        print(f"Processed: {plant['name']}")
```

## 📈 Performance Notes

### **Current Capabilities**
- ⚡ **16-year extraction** (2010-2025) - full historical data
- 🎯 **Both yield types** - Total and Specific in single run
- 💾 **Auto CSV export** - Timestamped files for reproducibility
- 🔄 **Automatic fallback** - HTTP → Browser when needed
- 📊 **Grand totals** - Calculated from parsed data
- 🎪 **Demo mode** - Ready-to-run examples

### **Optimization Tips**
- **Virtual environment** - Isolate dependencies
- **Cookie persistence** - Faster subsequent runs
- **Selective processing** - Parse only needed plants
- **Error handling** - Graceful degradation on failures

## 📝 Recent Updates

**Latest Enhancements:**
- ✨ **New `SunnyPortalTableParser`** class with enhanced parsing
- 🔄 **Dual HTTP/Browser extraction methods**
- 📊 **Automatic CSV export with timestamps**
- 🌐 **16-year comprehensive data coverage**
- 🎯 **Both yield types supported simultaneously**
- 📈 **Grand total calculations and validation**

---

**🎉 Ready for advanced Sunny Portal data extraction with enterprise-grade reliability!**
