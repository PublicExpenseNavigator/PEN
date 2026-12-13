# PEN
Continuous AI monitor for UK public spending and potential red flags

PEN – Public Expenditure Navigator

**Continuous local monitor for UK public spending data**

PEN automatically reviews publicly available contract and expenditure information from UK local authorities. It cross-checks suppliers against Companies House, applies simple rules, and uses a local language model to flag potential issues for human review.

It is a transparency tool. Findings are indicators only and require independent verification.

## Features

-Processes councils in sequence and remembers progress
-Pulls data from Contracts Finder, Find a Tender, and foreign aid / international grant notices
-Attempts to locate spending-over-£500 data
-Checks companies on Companies House (officers and persons with significant control)
-Detective-mode rules: shared directors, new companies, repeated suppliers, high-value and single-source awards
-Tracks a running “Money at risk” total from flagged findings
-Stores findings with confidence ratings, sources, and short reasons
-Clear progress display with current status and reason

## Requirements

- Python 3.11 or newer
- [Ollama](https://ollama.com) with a model installed (for example `qwen2.5:14b` or `qwen2.5:7b`)
- A free Companies House API key
- Windows, macOS, or Linux

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/PublicExpenseNavigator/pen.git
   cd pen
Install dependencies:

bash
pip install -r requirements.txt
Get a free Companies House API key:

Go to https://developer.company-information.service.gov.uk/
Create an account
Create an application
Copy your API key
Create a file named .env in the main project folder (the same folder as main.py) and add your key:

env
COMPANIES_HOUSE_API_KEY=your_actual_api_key_here
Save the file. Do not share or upload the .env file.

Load the council list (first time only):

bash
python load_councils.py
Run PEN:

bash
python main.py
View findings:

bash
python view_findings.py
Important
You must create your own .env file and add a Companies House API key for PEN to work.
Never commit or share your .env file.
All data comes from official public sources.
PEN does not make accusations. It only surfaces leads from open data.
This project is not affiliated with any government body.
Licence
MIT Licence
