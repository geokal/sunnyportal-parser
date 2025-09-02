import re
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime
import logging

class SunnyPortalAnalysisToolParser:
    def __init__(self, html_content):
        self.soup = BeautifulSoup(html_content, 'html.parser')
        self.data = {}
        
    def parse_analysis_tool_data(self):
        """Parse the analysis tool data from the HTML, or return preloaded data if present"""
        if self.data and isinstance(self.data, dict) and 'device_data' in self.data:
            return self.data
        try:
            # Extract device selection data
            device_data = self._extract_device_selection_data()
            
            # Extract chart configuration
            chart_config = self._extract_chart_configuration()
            
            # Extract date range information
            date_range = self._extract_date_range()
            
            # Extract active tab information
            active_tab = self._extract_active_tab()
            
            # Extract plant information
            plant_info = self._extract_plant_info()
            
            return {
                'device_data': device_data,
                'chart_config': chart_config,
                'date_range': date_range,
                'active_tab': active_tab,
                'plant_info': plant_info,
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            # Log the error for debugging purposes
            logging.error(f"Error parsing analysis tool: {str(e)}")
            return {"error": f"Error parsing analysis tool: {str(e)}"}
    
    def _extract_device_selection_data(self):
        """Extract device selection information"""
        device_data = {
            'devices': [],
            'complete_system_selected': False,
            'all_devices_selected': False,
            'display_type': 'absolute'  # absolute or specific
        }
        
        try:
            # Find the device selection table
            # The regex for id was too broad, it should be more specific to avoid false positives
            device_table = self.soup.find('table', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DeviceSelectionControl_SimpleCheckboxList')})
            
            if device_table:
                # Extract device checkboxes
                checkboxes = device_table.find_all('input', {'type': 'checkbox'})
                labels = device_table.find_all('label')
                
                # Ensure labels correspond to checkboxes, or handle cases where they might not
                for checkbox in checkboxes:
                    device_id = checkbox.get('value', '')
                    # Find the label associated with this checkbox
                    label_for_checkbox = self.soup.find('label', {'for': checkbox.get('id')})
                    device_name = label_for_checkbox.get_text(strip=True) if label_for_checkbox else f"Device {device_id}"
                    is_checked = 'checked' in checkbox.attrs
                    
                    device_data['devices'].append({
                        'id': device_id,
                        'name': device_name,
                        'selected': is_checked
                    })
            
            # Check if "Complete PV system" is selected
            complete_system_cb = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DeviceSelectionControl_PlantSelectionCheckBox')})
            if complete_system_cb:
                device_data['complete_system_selected'] = 'checked' in complete_system_cb.attrs
            
            # Check if "Select all devices" is selected
            select_all_cb = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DeviceSelectionControl_SelectAllCheckBox')})
            if select_all_cb:
                device_data['all_devices_selected'] = 'checked' in select_all_cb.attrs
            
            # Check display type (absolute or specific)
            absolute_radio = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DeviceSelectionControl_RadioButtonAbsolute')})
            if absolute_radio and 'checked' in absolute_radio.attrs:
                device_data['display_type'] = 'absolute'
            else:
                # Assuming 'specific' if absolute is not checked or not found
                specific_radio = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DeviceSelectionControl_RadioButtonSpecific')})
                if specific_radio and 'checked' in specific_radio.attrs:
                    device_data['display_type'] = 'specific'
                else:
                    device_data['display_type'] = 'unknown' # Default to unknown if neither is clearly selected
                
        except Exception as e:
            logging.error(f"Error extracting device data: {str(e)}")
        
        return device_data
    
    def _extract_chart_configuration(self):
        """Extract chart configuration information"""
        chart_config = {
            'chart_id': '',
            'slider_chart_id': '',
            'time_span': 'day',  # day, week, month, year, total
            'zoom_enabled': False,
            'download_enabled': False
        }
        
        try:
            # Extract chart IDs
            chart_id_elem = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_ChartControl_ChartID')})
            if chart_id_elem:
                chart_config['chart_id'] = chart_id_elem.get('value', '')
            
            slider_chart_id_elem = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_SliderControl_ChartID')})
            if slider_chart_id_elem:
                chart_config['slider_chart_id'] = slider_chart_id_elem.get('value', '')
            
            # Check if zoom is enabled (presence of button implies enabled)
            zoom_button = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_ChartControl_ZoomButton')})
            if zoom_button:
                chart_config['zoom_enabled'] = True
            
            # Check if download is enabled (presence of button implies enabled)
            download_button = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_ChartControl_DownloadButton')})
            if download_button:
                chart_config['download_enabled'] = True
            
            # Extract time span from active tab or hidden field if available
            # This logic might be better placed in _extract_active_tab or combined
            # For now, let's assume the active tab determines the time_span
            active_tab_name = self._extract_active_tab()['name']
            if active_tab_name in ['day', 'week', 'month', 'year', 'total']:
                chart_config['time_span'] = active_tab_name
                
        except Exception as e:
            logging.error(f"Error extracting chart config: {str(e)}")
        
        return chart_config
    
    def _extract_date_range(self):
        """Extract date range information"""
        date_range = {
            'from_date': '',
            'to_date': '',
            'from_month': '',
            'to_month': '',
            'from_year': '',
            'to_year': ''
        }
        
        try:
            # Extract date picker values
            from_date_input = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_DatePickerFrom')})
            to_date_input = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_DatePickerTo')})
            
            if from_date_input:
                date_range['from_date'] = from_date_input.get('value', '')
            if to_date_input:
                date_range['to_date'] = to_date_input.get('value', '')
            
            # Extract month and year pickers (these are typically select elements)
            from_month_select = self.soup.find('select', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_MonthPickerFrom')})
            to_month_select = self.soup.find('select', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_MonthPickerTo')})
            
            if from_month_select:
                selected_option = from_month_select.find('option', selected=True)
                if selected_option:
                    date_range['from_month'] = selected_option.get('value', '')
            
            if to_month_select:
                selected_option = to_month_select.find('option', selected=True)
                if selected_option:
                    date_range['to_month'] = selected_option.get('value', '')
            
            from_year_select = self.soup.find('select', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_YearPickerFrom')})
            to_year_select = self.soup.find('select', {'id': re.compile(r'ctl00_ContentPlaceHolder1_DateRangeControl_YearPickerTo')})
            
            if from_year_select:
                selected_option = from_year_select.find('option', selected=True)
                if selected_option:
                    date_range['from_year'] = selected_option.get('value', '')
            
            if to_year_select:
                selected_option = to_year_select.find('option', selected=True)
                if selected_option:
                    date_range['to_year'] = selected_option.get('value', '')
                    
        except Exception as e:
            logging.error(f"Error extracting date range: {str(e)}")
        
        return date_range
    
    def _extract_active_tab(self):
        """Extract the currently active tab"""
        active_tab = {
            'name': 'day',
            'index': 0
        }
        
        try:
            # Find the active tab based on class 'sptabactive'
            active_tab_elem = self.soup.find('span', {'class': 'sptabactive'})
            if active_tab_elem:
                tab_name = active_tab_elem.get_text(strip=True).lower()
                active_tab['name'] = tab_name
                
                # Determine index based on tab name
                tab_index_map = {'day': 0, 'week': 1, 'month': 2, 'year': 3, 'total': 4}
                active_tab['index'] = tab_index_map.get(tab_name, 0)
                    
        except Exception as e:
            logging.error(f"Error extracting active tab: {str(e)}")
        
        return active_tab
    
    def _extract_plant_info(self):
        """Extract plant information from the page"""
        plant_info = {
            'name': '',
            'oid': '',
            'user': ''
        }
        
        try:
            # Extract plant name from the header
            header = self.soup.find('h2', {'class': 'header'})
            if header:
                plant_info['name'] = header.get_text(strip=True)
            
            # Extract plant OID from hidden field
            plant_oid_input = self.soup.find('input', {'id': re.compile(r'ctl00_ContentPlaceHolder1_HiddenPlantOID')})
            if plant_oid_input:
                plant_info['oid'] = plant_oid_input.get('value', '')
            
            # Extract user name
            user_span = self.soup.find('span', {'id': re.compile(r'ctl00_ContentPlaceHolder1_lblUserName')})
            if user_span:
                plant_info['user'] = user_span.get_text(strip=True)
                
        except Exception as e:
            logging.error(f"Error extracting plant info: {str(e)}")
        
        return plant_info

    def get_device_dataframe(self):
        """Return device data as a pandas DataFrame"""
        data = self.parse_analysis_tool_data()
        
        if 'error' in data:
            return pd.DataFrame()
        
        devices = data['device_data']['devices']
        df = pd.DataFrame(devices)
        
        if not df.empty:
            # Add additional information
            df['complete_system_selected'] = data['device_data']['complete_system_selected']
            df['all_devices_selected'] = data['device_data']['all_devices_selected']
            df['display_type'] = data['device_data']['display_type']
        
        return df
