import re
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime

class SunnyPortalYearComparisonParser:
    def __init__(self, html_content):
        self.soup = BeautifulSoup(html_content, 'html.parser')
        self.data = {}
        
    def parse_year_comparison_data(self):
        """Parse the year comparison data from the HTML, or return preloaded data if present"""
        if self.data and isinstance(self.data, dict) and 'year_data' in self.data:
            return self.data
        # Find the data table
        data_table = self.soup.find('table', {'id': 'DataTableComparison'})
        
        if not data_table:
            return {"error": "Data table not found"}
        
        # Extract table rows
        rows = data_table.find_all('tr')
        
        # Parse header row to get column names
        header_row = rows[0]
        headers = [th.get_text(strip=True) for th in header_row.find_all('td')]
        
        # Process data rows
        year_data = {}
        for row in rows[1:]:
            cells = row.find_all('td')
            if not cells:
                continue
                
            # Get the row identifier (year or label)
            row_id = cells[0].get_text(strip=True)
            
            # Skip empty rows
            if not row_id:
                continue
                
            # Parse numerical values for each month
            monthly_data = {}
            total = None
            
            # The first header is usually empty or a label for the rows, so we skip it.
            # The last column is typically the total.
            for i, header in enumerate(headers[1:]):
                # Ensure we don't go out of bounds for cells
                if (i + 1) < len(cells): # +1 because headers[1:] starts from the second element
                    cell_text = cells[i + 1].get_text(strip=True)
                    
                    if cell_text: # Only process if cell_text is not empty
                        try:
                            # Handle percentage values and comma decimal separators
                            if '%' in cell_text:
                                value = float(cell_text.replace('%', '').replace(',', '.'))
                            else:
                                value = float(cell_text.replace(',', '.'))
                            monthly_data[header] = value
                            
                            # The last column in the *original* headers list (before slicing) is the total
                            # This check needs to be against the original headers length
                            if (i + 1) == len(headers) - 1: # Check if it's the second to last cell (which corresponds to the last header before 'Total')
                                total = value
                        except ValueError:
                            monthly_data[header] = None
                    else:
                        monthly_data[header] = None
            
            # Store the data
            if row_id.isdigit():  # It's a year
                year_data[int(row_id)] = {
                    'monthly_data': monthly_data,
                    'total': total
                }
            elif "Mean value" in row_id:
                year_data['mean'] = {
                    'monthly_data': monthly_data,
                    'total': total
                }
            elif "Year portion" in row_id:
                year_data['year_portion'] = {
                    'monthly_data': monthly_data,  # This will be percentages
                    'total': total  # This should be 100.00
                }
        
        # Extract the chart data from image map areas
        chart_data = self._extract_chart_data()
        
        return {
            'year_data': year_data,
            'chart_data': chart_data,
            'last_updated': datetime.now().isoformat()
        }
    
    def _extract_chart_data(self):
        """Extract data points from the chart image map"""
        chart_data = {}
        
        # Find the image map
        image_map = self.soup.find('map')
        if not image_map:
            return chart_data
        
        # Extract areas which contain data points
        areas = image_map.find_all('area')
        for area in areas:
            title = area.get('title', '')
            if title:
                # Parse the title to extract data
                # Example: "2011 January 7.37"
                parts = title.split('\n')
                if len(parts) >= 2:
                    data_point = {}
                    
                    # First part is the label (year and month or description)
                    label = parts[0].strip()
                    
                    # Second part is the value
                    value_part = parts[1].strip() if len(parts) > 1 else ""
                    
                    # Try to extract numerical value
                    # The regex was too specific, only matching digits followed by a dot and digits.
                    # It should also handle integers or values with comma as decimal separator.
                    value_match = re.search(r'([\d.,]+)(?:\s*[%])?$', value_part)
                    if value_match:
                        try:
                            # Replace comma with dot for float conversion
                            value_str = value_match.group(1).replace(',', '.')
                            data_point['value'] = float(value_str)
                        except ValueError:
                            data_point['value'] = None # Handle cases where conversion fails
                    else:
                        data_point['value'] = None
                    
                    # Try to identify if this is a year/month data point
                    year_month_match = re.match(r'(\d{4})\s+([A-Za-z]+)', label)
                    if year_month_match:
                        data_point['year'] = int(year_month_match.group(1))
                        data_point['month'] = year_month_match.group(2)
                        chart_data[f"{data_point['year']}_{data_point['month']}"] = data_point
                    else:
                        # Might be a mean value or other data
                        chart_data[label] = data_point
        
        return chart_data

    def get_dataframe(self):
        """Return the data as a pandas DataFrame"""
        data = self.parse_year_comparison_data()
        
        if 'error' in data:
            return pd.DataFrame()
        
        # Create a DataFrame from the year data
        rows = []
        for year, year_data in data['year_data'].items():
            # Ensure 'monthly_data' and 'total' keys exist before accessing
            if isinstance(year, int) and 'monthly_data' in year_data and 'total' in year_data:  # Only process actual years
                row = {'Year': year}
                row.update(year_data['monthly_data'])
                row['Total'] = year_data['total']
                rows.append(row)
        
        # Sort by year
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values('Year').reset_index(drop=True)
        
        return df
