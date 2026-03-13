import csv
import re
from pathlib import Path


INPUT_CSV = "data_eng_courses.csv"
OUTPUT_MD = "data_eng_courses.md"


def clean_text(text: str) -> str:
    if text is None:
        return ""
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def markdown_escape(text: str) -> str:
    text = clean_text(text)
    text = text.replace("|", "\\|")
    return text


def format_keywords(raw_keywords: str) -> str:
    raw_keywords = clean_text(raw_keywords)
    if not raw_keywords:
        return "_No keywords_"

    keywords = [kw.strip() for kw in raw_keywords.split(",") if kw.strip()]
    if not keywords:
        return "_No keywords_"

    return " · ".join(f"`{kw}`" for kw in keywords)


def format_course_block(course: dict, index: int) -> str:
    title = markdown_escape(course.get("title", "Untitled"))
    description = clean_text(course.get("description", ""))
    url = clean_text(course.get("url", ""))
    subject = markdown_escape(course.get("subject", ""))
    keywords = format_keywords(course.get("matched_keywords", ""))

    lines = [
        f"### {index}. {title}",
        "",
        f"**Link:** [{url}]({url})" if url else "**Link:** _Missing_",
        f"**Keywords:** {keywords}",
    ]

    if subject:
        lines.append(f"**Newsletter:** {subject}")

    if description:
        lines.extend([
            "",
            description
        ])

    lines.append("")
    return "\n".join(lines)


def load_courses(csv_path: str) -> list[dict]:
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    cleaned = []
    for row in rows:
        cleaned.append({
            "title": clean_text(row.get("title", "")),
            "description": clean_text(row.get("description", "")),
            "url": clean_text(row.get("url", "")),
            "subject": clean_text(row.get("subject", "")),
            "matched_keywords": clean_text(row.get("matched_keywords", "")),
        })

    return cleaned


def deduplicate_courses(courses: list[dict]) -> list[dict]:
    seen = set()
    unique = []

    for course in courses:
        key = (
            course["title"].strip().lower(),
            course["url"].strip().lower(),
        )
        if key not in seen:
            seen.add(key)
            unique.append(course)

    return unique


def count_keywords(raw_keywords: str) -> int:
    raw_keywords = clean_text(raw_keywords)
    if not raw_keywords:
        return 0

    keywords = [kw.strip() for kw in raw_keywords.split(",") if kw.strip()]
    return len(keywords)


def sort_courses(courses: list[dict]) -> list[dict]:
    return sorted(
        courses,
        key=lambda c: (
            -count_keywords(c.get("matched_keywords", "")),
            c.get("title", "").lower(),
            c.get("url", "").lower(),
        )
    )



def build_markdown(courses: list[dict]) -> str:
    lines = [
        "# Data Engineering Courses from freeCodeCamp Newsletter",
        "",
        f"Total courses: **{len(courses)}**",
        "",
        "Generated automatically from `data_eng_courses.csv`.",
        "",
        "## Course List",
        "",
    ]

    for i, course in enumerate(courses, start=1):
        lines.append(format_course_block(course, i))

    return "\n".join(lines).strip() + "\n"


def main():
    if not Path(INPUT_CSV).exists():
        raise FileNotFoundError(f"Could not find input file: {INPUT_CSV}")

    courses = load_courses(INPUT_CSV)
    courses = deduplicate_courses(courses)
    courses = sort_courses(courses)

    markdown = build_markdown(courses)

    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(markdown)

    print(f"Saved {len(courses)} courses to {OUTPUT_MD}")


if __name__ == "__main__":
    main()
