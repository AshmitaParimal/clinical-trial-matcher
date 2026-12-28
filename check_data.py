import json
from collections import Counter

with open("trials_raw.json") as file:
    trials = json.load(file)

print("Total trials:", len(trials))

for field in trials[0]:
    missing = 0
    for trial in trials:
        if not trial[field]:
            missing += 1
    print(field, "missing:", missing)

ids = []
statuses = []
for trial in trials:
    ids.append(trial["id"])
    statuses.append(trial["status"])

print("Duplicate IDs:", len(ids) - len(set(ids)))
print(Counter(statuses))
print("\nMinimum age formats:")
print(set(str(trial["min_age"]) for trial in trials))

print("\nMaximum age formats:")
print(set(str(trial["max_age"]) for trial in trials))