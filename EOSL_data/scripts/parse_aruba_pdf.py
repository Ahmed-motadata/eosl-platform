import requests
import pdfplumber
import io

url = "https://asp-documents.arubanetworks.com/portals/0/el/EOS_AP-13x.pdf"
headers = {'User-Agent': 'Mozilla/5.0'}

r = requests.get(url, headers=headers)
r.raise_for_status()

with pdfplumber.open(io.BytesIO(r.content)) as pdf:
    for i, page in enumerate(pdf.pages):
        text = page.extract_text()
        print(f"--- Page {i+1} Text ---")
        print(text)
        print("===")
