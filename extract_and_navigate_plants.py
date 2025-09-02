import json
import re
import webbrowser

# Sample data (the provided dictionary)
data = {'iTotalRecords': 6, 'iTotalDisplayRecords': 6, 'sEcho': '2', 'sColumns': None, 'aaData': [{'DT_RowId': '4cbc0e79-03ee-4e08-ad1c-c82e07128c00', 'PlantOid': '4cbc0e79-03ee-4e08-ad1c-c82e07128c00', 'PlantName': '1..T MECASOLAR 2AXIS DEXAMENI', 'Link': "<a href='/RedirectToPlant/4cbc0e79-03ee-4e08-ad1c-c82e07128c00'>1..T MECASOLAR 2AXIS DEXAMENI</a><span style='float:right'></span>", 'PeakPower': '80.00', 'PeakPowerValue': 80, 'YieldToday': '654.41', 'YieldTodayValue': 654.405, 'YieldYesterday': '709.25', 'YieldYesterdayValue': 709.254, 'YieldPreMonth': '19,258.02', 'YieldPreMonthValue': 19258.015, 'YieldMonth': '1,363.66', 'YieldMonthValue': 1363.659, 'YieldTotal': '2,470,611.24', 'YieldTotalValue': 2470611.236, 'PerformanceMonth': '17.05', 'PerformanceMonthValue': 17.046, 'PerformanceYear': '1,574.70', 'PerformanceYearValue': 1574.7}, {'DT_RowId': 'c6a9a709-1321-4086-8e77-a869f21b7d59', 'PlantOid': 'c6a9a709-1321-4086-8e77-a869f21b7d59', 'PlantName': '11. T Ag.Deka Kounalis', 'Link': "<a href='/RedirectToPlant/c6a9a709-1321-4086-8e77-a869f21b7d59'>11. T Ag.Deka Kounalis</a><span style='float:right'></span>", 'PeakPower': '80.00', 'PeakPowerValue': 80, 'YieldToday': '480.74', 'YieldTodayValue': 480.738, 'YieldYesterday': '470.33', 'YieldYesterdayValue': 470.327, 'YieldPreMonth': '14,486.69', 'YieldPreMonthValue': 14486.689, 'YieldMonth': '951.07', 'YieldMonthValue': 951.065, 'YieldTotal': '2,715,024.85', 'YieldTotalValue': 2715024.854, 'PerformanceMonth': '11.89', 'PerformanceMonthValue': 11.888, 'PerformanceYear': '1,248.85', 'PerformanceYearValue': 1248.849}, {'DT_RowId': 'bf23453d-9df7-4ac5-924f-30854135dd15', 'PlantOid': 'bf23453d-9df7-4ac5-924f-30854135dd15', 'PlantName': '14. F Moroni Fragiadakis', 'Link': "<a href='/RedirectToPlant/bf23453d-9df7-4ac5-924f-30854135dd15'>14. F Moroni Fragiadakis</a><span style='float:right'></span>", 'PeakPower': '80.00', 'PeakPowerValue': 80, 'YieldToday': 'No data', 'YieldTodayValue': None, 'YieldYesterday': 'No data', 'YieldYesterdayValue': None, 'YieldPreMonth': '9,699.26', 'YieldPreMonthValue': 9699.257, 'YieldMonth': 'No data', 'YieldMonthValue': None, 'YieldTotal': '1,691,991.32', 'YieldTotalValue': 1691991.315, 'PerformanceMonth': 'No data', 'PerformanceMonthValue': None, 'PerformanceYear': '1,178.09', 'PerformanceYearValue': 1178.09}, {'DT_RowId': 'b47d949f-6403-4cf1-8ea7-68051549ed8d', 'PlantOid': 'b47d949f-6403-4cf1-8ea7-68051549ed8d', 'PlantName': 'Plastika Kritis VIPE ', 'Link': "<a href='/RedirectToPlant/b47d949f-6403-4cf1-8ea7-68051549ed8d'>Plastika Kritis VIPE </a><span style='float:right'></span>", 'PeakPower': '80.07', 'PeakPowerValue': 80.07, 'YieldToday': 'No data', 'YieldTodayValue': None, 'YieldYesterday': 'No data', 'YieldYesterdayValue': None, 'YieldPreMonth': 'No data', 'YieldPreMonthValue': None, 'YieldMonth': 'No data', 'YieldMonthValue': None, 'YieldTotal': '0.00', 'YieldTotalValue': 0, 'PerformanceMonth': 'No data', 'PerformanceMonthValue': None, 'PerformanceYear': 'No data', 'PerformanceYearValue': None}, {'DT_RowId': 'c9dda5db-25a7-4fea-94a6-a564091e5f7b', 'PlantOid': 'c9dda5db-25a7-4fea-94a6-a564091e5f7b', 'PlantName': ' 1..T MECASOLAR 2AXIS KARAVAS', 'Link': "<a href='/RedirectToPlant/c9dda5db-25a7-4fea-94a6-a564091e5f7b'> 1..T MECASOLAR 2AXIS KARAVAS</a><span style='float:right'></span>", 'PeakPower': '84.20', 'PeakPowerValue': 84.2, 'YieldToday': '598.66', 'YieldTodayValue': 598.664, 'YieldYesterday': '658.63', 'YieldYesterdayValue': 658.625, 'YieldPreMonth': '18,886.74', 'YieldPreMonthValue': 18886.742, 'YieldMonth': '1,257.29', 'YieldMonthValue': 1257.289, 'YieldTotal': '2,484,764.30', 'YieldTotalValue': 2484764.303, 'PerformanceMonth': '14.93', 'PerformanceMonthValue': 14.932, 'PerformanceYear': '1,388.49', 'PerformanceYearValue': 1388.494}, {'DT_RowId': '9a2e78d6-6b57-475f-866a-79d3b5be4ead', 'PlantOid': '9a2e78d6-6b57-475f-866a-79d3b5be4ead', 'PlantName': 'F K.Chorio Frantzeskakis', 'Link': "<a href='/RedirectToPlant/9a2e78d6-6b57-475f-866a-79d3b5be4ead'>F K.Chorio Frantzeskakis</a><span style='float:right'></span>", 'PeakPower': '89.00', 'PeakPowerValue': 89, 'YieldToday': 'No data', 'YieldTodayValue': None, 'YieldYesterday': 'No data', 'YieldYesterdayValue': None, 'YieldPreMonth': 'No data', 'YieldPreMonthValue': None, 'YieldMonth': 'No data', 'YieldMonthValue': None, 'YieldTotal': '0.00', 'YieldTotalValue': 0, 'PerformanceMonth': 'No data', 'PerformanceMonthValue': None, 'PerformanceYear': 'No data', 'PerformanceYearValue': None}]}

def extract_plant_links(data):
    plants = data.get('aaData', [])
    plant_links = []
    for plant in plants:
        plant_oid = plant.get('PlantOid')
        link_html = plant.get('Link', '')
        # Extract href value from the Link HTML string
        match = re.search(r'href=[\'"]([^\'"]+)[\'"]', link_html)
        href = match.group(1) if match else None
        plant_links.append((plant_oid, href))
    return plant_links

def open_plant_pages(plant_links, base_url="https://www.sunnyportal.com"):
    for plant_oid, href in plant_links:
        if href:
            full_url = base_url + href
            print(f"Opening plant page for PlantOid {plant_oid}: {full_url}")
            webbrowser.open(full_url)

if __name__ == "__main__":
    plant_links = extract_plant_links(data)
    open_plant_pages(plant_links)
