import requests
import json

url = "https://clinicaltrials.gov/api/v2/studies"
params = {"query.cond": "diabetes", "pageSize": 1}

response = requests.get(url, params=params, timeout=30)
response.raise_for_status()

study = response.json()["studies"][0]
sections = study["protocolSection"]

print(sections.keys())
print(json.dumps(sections.get("eligibilityModule", {}), indent=2))