import base64
import csv
import os
import pickle
import re
from urllib.parse import urlparse, urlunparse
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# Zawęziłem keywordy do bardziej data-engineeringowych,
# żeby ograniczyć false positives typu podcasty, donate, ogólne Python/JS.
DATA_ENG_KEYWORDS = [
    "data engineering",
    "data engineer",
    "etl",
    "elt",
    "pipeline",
    "pipelines",
    "orchestration",
    "airflow",
    "dbt",
    "spark",
    "kafka",
    "warehouse",
    "warehouses",
    "data lake",
    "data lakes",
    "lakehouse",
    "sql",
    "database",
    "databases",
    "postgres",
    "postgresql",
    "snowflake",
    "databricks",
    "redshift",
    "bigquery",
    "duckdb",
    "dlt",
    "mlops",
    "data lineage",
    "vector database",
    "vector databases",
]

# Linki, których nie chcemy w CSV.
EXCLUDED_URL_PARTS = [
    "/donate",
    "/ue/",
    "podcast",
    "contributors",
    "interview",
    "documentary",
]

# Dodatkowe słowa sugerujące, że to faktycznie materiał edukacyjny.
RESOURCE_HINTS = [
    "course",
    "courses",
    "curriculum",
    "certification",
    "handbook",
    "tutorial",
    "guide",
    "book",
    "training",
    "bootcamp",
]

load_dotenv(dotenv_path="secrets/.env")

CLIENT_SECRET_PATH = os.getenv("GOOGLE_CLIENT_SECRET_PATH")

if not CLIENT_SECRET_PATH:
    raise ValueError(
        "Missing GOOGLE_CLIENT_SECRET_PATH in secrets/.env"
    )


def get_gmail_service():
    creds = None

    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CLIENT_SECRET_PATH,
                SCOPES,
            )
            creds = flow.run_local_server(
                host="127.0.0.1",
                port=8080,
                open_browser=False,
            )

        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)

    return build("gmail", "v1", credentials=creds)


def fetch_fcc(service, max_results=100):
    results = service.users().messages().list(
        userId="me",
        q="from:quincy@freecodecamp.org",
        maxResults=max_results,
    ).execute()

    return results.get("messages", [])


def get_email_message(service, msg_id):
    return service.users().messages().get(
        userId="me",
        id=msg_id,
        format="full",
    ).execute()


def get_subject_from_message(message):
    headers = message.get("payload", {}).get("headers", [])
    for header in headers:
        if header.get("name", "").lower() == "subject":
            return header.get("value", "")
    return "(no subject)"


def extract_body_from_payload(payload):
    mime_type = payload.get("mimeType", "")
    body = payload.get("body", {})
    data = body.get("data")

    if data and mime_type in ("text/html", "text/plain"):
        try:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        except Exception:
            return ""

    for part in payload.get("parts", []):
        content = extract_body_from_payload(part)
        if content:
            return content

    return ""


def get_email_body(service, msg_id):
    message = get_email_message(service, msg_id)
    subject = get_subject_from_message(message)
    body = extract_body_from_payload(message["payload"])
    return body, subject


def body_to_text(raw_body):
    if not raw_body:
        return ""

    looks_like_html = any(
        tag in raw_body.lower() for tag in ["<html", "<body", "<div", "<table", "<pre", "<a "]
    )

    if looks_like_html:
        soup = BeautifulSoup(raw_body, "lxml")
        text = soup.get_text("\n")
    else:
        text = raw_body

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    clean = parsed._replace(query="", fragment="")
    normalized = urlunparse(clean).rstrip("/")
    return normalized

def slug_to_title(url):
    path = urlparse(url).path.strip("/")
    slug = path.split("/")[-1] if path else ""

    if not slug:
        return url

    words = slug.split("-")
    acronyms = {
        "sql": "SQL",
        "etl": "ETL",
        "elt": "ELT",
        "dbt": "dbt",
        "aws": "AWS",
        "gcp": "GCP",
        "api": "API",
        "apis": "APIs",
        "mcp": "MCP",
        "rag": "RAG",
        "llm": "LLM",
        "llms": "LLMs",
        "mlops": "MLOps",
        "gpu": "GPU",
        "gpus": "GPUs",
        "ci": "CI",
        "cd": "CD",
        "postgresql": "PostgreSQL",
        "javascript": "JavaScript",
        "nextjs": "Next.js",
        "nodejs": "Node.js",
        "threejs": "Three.js",
        "vuejs": "Vue.js",
    }

    titled_words = []
    for word in words:
        lw = word.lower()
        titled_words.append(acronyms.get(lw, lw.capitalize()))

    title = " ".join(titled_words)
    title = re.sub(r"\bCI CD\b", "CI/CD", title)
    title = re.sub(r"\bCs50\b", "CS50", title)
    title = re.sub(r"\bAi\b", "AI", title)
    return title.strip()


def clean_description(line):
    line = re.sub(r"https?://\S+", "", line).strip()
    line = re.sub(r"^\d+\.\s*", "", line).strip()
    line = re.sub(r"\s+", " ", line)
    return line


def is_excluded(url, line):
    url_l = url.lower()
    line_l = line.lower()

    if any(part in url_l for part in EXCLUDED_URL_PARTS):
        return True

    if "if these aren't worth your time" in line_l:
        return True
    if "teacher and founder of freecodecamp.org" in line_l:
        return True
    if "quote of the week" in line_l:
        return True

    return False


def is_relevant(description, subject, url):
    haystack = f"{description} {subject} {url}".lower()
    matched_keywords = [kw for kw in DATA_ENG_KEYWORDS if kw in haystack]
    matched_hints = [hint for hint in RESOURCE_HINTS if hint in haystack]

    if not matched_keywords:
        return False, []

    # Jeśli to wygląda na podcast/donate/unsubscribe, odrzuć.
    if any(bad in haystack for bad in ["podcast", "/donate", "/ue/", "interview"]):
        return False, []

    # Chcemy materiały edukacyjne, nie przypadkowe wzmianki.
    if not matched_hints and not any(
        kw in haystack
        for kw in [
            "sql",
            "postgres",
            "postgresql",
            "etl",
            "elt",
            "pipeline",
            "pipelines",
            "airflow",
            "dbt",
            "spark",
            "kafka",
            "warehouse",
            "data lake",
            "lakehouse",
            "databricks",
            "snowflake",
        ]
    ):
        return False, []

    return True, matched_keywords


def extract_courses(body, subject):
    text = body_to_text(body)
    if not text:
        return []

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    courses = []

    for line in lines:
        # Interesują nas głównie numerowane punkty newslettera.
        if not re.match(r"^\d+\.\s+", line):
            continue

        urls = re.findall(r"https?://[^\s]+", line)
        if not urls:
            continue

        url = normalize_url(urls[0])

        if is_excluded(url, line):
            continue

        description = clean_description(line)
        relevant, matched_keywords = is_relevant(description, subject, url)

        if not relevant:
            continue

        title = slug_to_title(url)

        courses.append(
            {
                "title": title,
                "description": description,
                "url": url,
                "subject": subject,
                "matched_keywords": ", ".join(sorted(set(matched_keywords))),
            }
        )

    return courses


def deduplicate_courses(courses):
    unique = []
    seen = set()

    for course in courses:
        key = (
            normalize_url(course["url"]).lower(),
            course["title"].strip().lower(),
        )
        if key not in seen:
            seen.add(key)
            unique.append(course)

    return unique


def main():
    service = get_gmail_service()
    messages = fetch_fcc(service, max_results=100)

    all_courses = []

    for msg in messages:
        body, subject = get_email_body(service, msg["id"])
        if not body:
            continue

        courses = extract_courses(body, subject)
        all_courses.extend(courses)

    unique_courses = deduplicate_courses(all_courses)

    with open("data_eng_courses.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["title", "description", "url", "subject", "matched_keywords"],
        )
        writer.writeheader()
        writer.writerows(unique_courses)

    print(f"Found {len(unique_courses)} unique data engineering courses.")


if __name__ == "__main__":
    main()
