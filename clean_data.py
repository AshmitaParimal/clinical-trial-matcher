import json
# Function to convert age into months
def convert_age_to_months(age):
    if age is None:
        return None

    number, unit = age.split()
    number = int(number)

    if unit in ["Year", "Years"]:
        return number * 12

    elif unit in ["Month", "Months"]:
        return number

    else:
        return None


# Load the original trial data
with open("trials_raw.json", "r") as file:
    trials = json.load(file)


# Convert minimum and maximum ages into months
for trial in trials:
    trial["min_age_months"] = convert_age_to_months(trial["min_age"])
    trial["max_age_months"] = convert_age_to_months(trial["max_age"])


# Display an example of age conversion
print("\nAge conversion example:")
print("Original minimum age:", trials[0]["min_age"])
print("Converted minimum age:", trials[0]["min_age_months"])

print("\nTotal trials loaded:", len(trials))


# Test the age conversion function
print("\nFunction tests:")
print(convert_age_to_months("20 Years"))
print(convert_age_to_months("1 Month"))
print(convert_age_to_months("3 Months"))
print(convert_age_to_months(None))


# Save the cleaned data into a new JSON file
with open("trials_clean.json", "w") as file:
    json.dump(trials, file, indent=2)

print("\nCleaned data saved successfully!")
# Verify the cleaned dataset
with open("trials_clean.json", "r") as file:
    cleaned_trials = json.load(file)

print("\nVerification:")
print("Total cleaned trials:", len(cleaned_trials))
print("New minimum age field:", cleaned_trials[0]["min_age_months"])
print("New maximum age field:", cleaned_trials[0]["max_age_months"])