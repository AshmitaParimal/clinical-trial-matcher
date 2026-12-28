import requests

url = "https://clinicaltrials.gov/api/v2/studies"
params = {"query.cond": "diabetes", "pageSize": 3}

response = requests.get(url, params=params, timeout=30)
print("Status code:", response.status_code)
response.raise_for_status()

data = response.json()

for study in data["studies"]:
    info = study["protocolSection"]["identificationModule"]
    print(info["nctId"], "-", info["briefTitle"])