import json
import requests

with open("trials_clean.json") as file:
    ids = [t["id"] for t in json.load(file)]

extra = {}
for start in range(0, len(ids), 100):
    params = {"filter.ids": "|".join(ids[start:start + 100]), "pageSize": 100}
    response = requests.get("https://clinicaltrials.gov/api/v2/studies", params=params, timeout=30)
    response.raise_for_status()

    for study in response.json()["studies"]:
        s = study["protocolSection"]
        design = s.get("designModule", {})
        sponsor = s.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
        places = s.get("contactsLocationsModule", {}).get("locations", [])
        extra[s["identificationModule"]["nctId"]] = {
            "study_type": design.get("studyType", "Not listed"),
            "phases": design.get("phases", []),
            "enrollment": design.get("enrollmentInfo", {}).get("count"),
            "sponsor": sponsor.get("name", "Not listed"),
            "sponsor_type": sponsor.get("class", "Not listed"),
            "countries": sorted({p["country"] for p in places if p.get("country")}),
        }

with open("trials_extra.json", "w") as file:
    json.dump(extra, file, indent=2)
print("Saved details for", len(extra), "trials")