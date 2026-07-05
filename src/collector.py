import requests
import os
from dotenv import load_dotenv
from datetime import datetime
from database import init_db, job_exists, save_job

load_dotenv()

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

KEYWORDS = [
    "Chief Data Officer",
    "CDAO",
    "Director Data AI",
    "Head of Data AI",
    "VP Data"
]

COUNTRIES = ["es", "gb", "de", "nl"]

def fetch_jobs(keyword, country, page=1, results_per_page=20):
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "what": keyword,
        "results_per_page": results_per_page,
        "content-type": "application/json"
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json().get("results", [])
    else:
        print(f"Error {response.status_code} para keyword '{keyword}' en país '{country}'")
        return []

def parse_job(raw):
    return {
        "id": raw.get("id"),
        "title": raw.get("title"),
        "company": raw.get("company", {}).get("display_name"),
        "location": raw.get("location", {}).get("display_name"),
        "description": raw.get("description"),
        "url": raw.get("redirect_url"),
        "salary_min": raw.get("salary_min"),
        "salary_max": raw.get("salary_max"),
        "date_posted": raw.get("created")
    }

def collect():
    init_db()
    total_new = 0

    for country in COUNTRIES:
        for keyword in KEYWORDS:
            print(f"Buscando '{keyword}' en '{country}'...")
            results = fetch_jobs(keyword, country)
            for raw in results:
                job = parse_job(raw)
                if not job["id"]:
                    continue
                if not job_exists(job["id"]):
                    save_job(job)
                    total_new += 1
                    print(f"  + Nueva oferta: {job['title']} - {job['company']}")
                else:
                    print(f"  ~ Ya existe: {job['title']}")

    print(f"\nTotal ofertas nuevas: {total_new}")
    return total_new

if __name__ == "__main__":
    collect()