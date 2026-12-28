import requests
import json

url = "https://clinicaltrials.gov/api/v2/studies"
params = {
    "query.cond": "diabetes",
    "pageSize": 100,
    "filter.overallStatus": "RECRUITING|NOT_YET_RECRUITING",
}

trials = []

for page in range(5):
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    for study in data["studies"]:
        sections = study["protocolSection"]
        ident = sections.get("identificationModule", {})
        desc = sections.get("descriptionModule", {})
        elig = sections.get("eligibilityModule", {})
        status = sections.get("statusModule", {})

        trial = {
            "id": ident.get("nctId"),
            "title": ident.get("briefTitle"),
            "summary": desc.get("briefSummary"),
            "status": status.get("overallStatus"),
            "criteria": elig.get("eligibilityCriteria"),
            "sex": elig.get("sex"),
            "min_age": elig.get("minimumAge"),
            "max_age": elig.get("maximumAge"),
        }
        trials.append(trial)

    print("Page", page + 1, "done. Total:", len(trials))

    token = data.get("nextPageToken")
    if not token:
        break
    params["pageToken"] = token

with open("trials_raw.json", "w") as file:
    json.dump(trials, file, indent=2)

print("Saved", len(trials), "trials")