import difflib
import json

from config import PARENT_NAME
from crm import list_accounts


def norm(text):
    return " ".join((text or "").lower().split())


def similarity(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def main():
    with open("communities.json", encoding="utf-8") as f:
        communities = json.load(f)

    accounts = list_accounts()
    print(f"{len(communities)} communities on website, {len(accounts)} CRM accounts")

    if accounts:
        print("Fields in the first CRM account:", list(accounts[0].keys()))

    print("\nMatches (website name -> best CRM account):")
    for c in communities:
        best, score = None, 0.0
        for a in accounts:
            s = similarity(c["name"], a.get("name"))
            if s > score:
                best, score = a, s

        if best is None:
            print(f"  {c['name']}  ->  NO MATCH")
            continue

        print(
            f"  {c['name']}  ->  {best.get('name')}  "
            f"score={score:.2f}  id={best.get('id')}  parent_id={best.get('parent_id')}"
        )

    parent_hits = [a for a in accounts if norm(a.get("name")) == norm(PARENT_NAME)]
    print(f"\nCRM accounts named '{PARENT_NAME}': {len(parent_hits)}")


if __name__ == "__main__":
    main()