# freeCodeCamp Data Engineering Course Extractor

Python project for extracting data-engineering-related learning resources from freeCodeCamp newsletters in Gmail and exporting them to structured files.

## Overview

This project connects to Gmail through the Gmail API, reads freeCodeCamp newsletter emails, filters links related to data engineering, and saves the results to a CSV file.

Then a second script transforms the CSV into a clean Markdown document with:
- course titles
- descriptions
- source links
- newsletter subjects
- matched keywords

The goal is to automatically build a personal learning backlog from newsletter content instead of manually browsing old emails.

## Features

- Reads freeCodeCamp newsletters from Gmail
- Extracts course/resource links from email content
- Filters results using data-engineering-related keywords
- Normalizes and deduplicates extracted entries
- Saves structured output to CSV
- Converts CSV into a readable Markdown course list
- Sorts courses by the number of matched keywords

## Project Structure

```text
.
├── fcc_courses.py
├── csv_to_markdown.py
├── data_eng_courses.csv
├── data_eng_courses.md
├── token.pickle
├── secrets/
│   └── client_secret_*.json
├── venv/                # or .venv/
└── README.md
```

## How It Works

### 1. Gmail extraction

`fcc_courses.py`:
- authenticates with Gmail using OAuth
- fetches newsletter emails from `quincy@freecodecamp.org`
- extracts message body content
- converts HTML or plain-text email content into normalized text
- finds numbered newsletter items with URLs
- filters entries using data engineering keywords
- writes the results to `data_eng_courses.csv`

### 2. Markdown generation

`csv_to_markdown.py`:
- reads `data_eng_courses.csv`
- deduplicates rows
- sorts courses by keyword count
- generates a formatted `data_eng_courses.md`

## Requirements

- Python 3.10+
- Gmail account
- Google Cloud project
- Gmail API enabled
- OAuth client credentials for a desktop app

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <your-repo-folder>
```

### 2. Create and activate a virtual environment

#### Windows

```bash
python -m venv venv
venv\Scriptsctivate
```

#### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install google-api-python-client google-auth google-auth-oauthlib beautifulsoup4 lxml
```

## Google Cloud Setup

1. Create a project in Google Cloud Console
2. Enable the Gmail API
3. Configure the OAuth consent screen
4. Choose **User Data**
5. Create an OAuth client of type **Desktop app**
6. Download the credentials JSON file
7. Put it inside the `secrets/` directory

Example:

```text
secrets/client_secret_xxxxxxxxxxxxxxxxxxxxx.json
```

## First Run

On first run, the script opens an OAuth flow in the browser.  
After successful authorization, a local `token.pickle` file is created so that future runs can reuse the token.

Run the extractor:

```bash
python fcc_courses.py
```

Then generate Markdown:

```bash
python csv_to_markdown.py
```

## Output Files

### `data_eng_courses.csv`

The CSV contains structured course data with these columns:

- `title`
- `description`
- `url`
- `subject`
- `matched_keywords`

### `data_eng_courses.md`

The Markdown file contains a cleaned and readable list of extracted resources, sorted by relevance.

## Example CSV Row

```csv
title,description,url,subject,matched_keywords
Learn Databases And SQL From Harvard University,"freeCodeCamp just published an in-depth Harvard course that will teach you SQL and relational databases...",https://www.freecodecamp.org/news/learn-databases-and-sql-from-harvard-university,Learn SQL and Relational Databases from Harvard [Free 11-hour Course],"database, databases, postgres, postgresql, sql"
```

## Example Markdown Entry

```md
### 1. Learn Databases And SQL From Harvard University

**Link:** https://www.freecodecamp.org/news/learn-databases-and-sql-from-harvard-university  
**Keywords (5):** `database` · `databases` · `postgres` · `postgresql` · `sql`  
**Newsletter:** Learn SQL and Relational Databases from Harvard [Free 11-hour Course]

freeCodeCamp just published an in-depth Harvard course that will teach you SQL and relational databases...
```

## Sorting Logic

Courses are sorted by:
1. descending number of matched keywords
2. alphabetical title
3. alphabetical URL

This makes the most data-engineering-relevant resources appear first.

## Configuration

You can customize the extractor by editing:
- `DATA_ENG_KEYWORDS` in `fcc_courses.py`
- excluded links like `podcast`, `donate`, or unsubscribe URLs
- sort logic in `csv_to_markdown.py`

## Suggested `.gitignore`

```gitignore
/venv/
/.venv/
/secrets/
token.pickle
data_eng_courses.csv
data_eng_courses.md
debug_output.txt
__pycache__/
*.pyc
```

## Limitations

- The quality of extraction depends on the structure of freeCodeCamp newsletter emails
- Some borderline resources may still match if they contain relevant keywords
- The script currently rebuilds the CSV from scratch on each run unless you implement incremental logic

## Future Improvements

Possible next steps:
- incremental processing of only new emails
- fetching real page titles from freeCodeCamp pages
- better classification of courses vs articles vs books vs handbooks
- scoring courses by stronger relevance rules
- exporting to Notion or a database
- turning this into a small CLI tool

## Why This Project Is Useful

This project is a practical example of:
- Gmail API integration
- OAuth authentication
- email parsing
- text processing
- keyword-based filtering
- CSV and Markdown export
- lightweight automation for personal knowledge management

It is also a nice portfolio project for data engineering / automation / Python scripting practice.

## License

You can use and modify this project for personal learning and portfolio purposes.
