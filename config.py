import os

from dotenv import load_dotenv

load_dotenv()

SITE_URL = "https://analyst-assessment-production.up.railway.app"
COMMUNITIES_URL = SITE_URL + "/communities"
CRM_URL = "https://analyst-assessment-production.up.railway.app/api/v1"

CRM_TOKEN = os.getenv("CRM_TOKEN", "").strip()
PARENT_NAME = "Bellhaven Senior Living"  # must match the parent account name in the CRM exactly

if not CRM_TOKEN:
    raise SystemExit("CRM_TOKEN is missing. Add it to the .env file in the bellhaven/ folder.")