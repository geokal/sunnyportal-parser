from bs4 import BeautifulSoup

# Read the content of the file
with open('YearComparison.aspx', 'r', encoding='utf-8') as file:
    content = file.read()

# Parse the HTML content
soup = BeautifulSoup(content, 'html.parser')

# Find the table by its ID
table = soup.find('table', {'id': 'DataTableComparison'})

# Extract the headers
headers = [header.text.strip() for header in table.find_all('th')]

# Extract the rows
rows = []
for row in table.find_all('tr'):
    cells = row.find_all('td')
    if cells:
        rows.append([cell.text.strip() for cell in cells])

# Print the headers and rows
print("Headers:", headers)
for row in rows:
    print(row)
