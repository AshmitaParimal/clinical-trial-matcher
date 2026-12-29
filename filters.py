def convert_age_to_months(age):
    if age is None:
        return None
    number, unit = age.split()
    if unit in ["Year", "Years"]:
        return int(number) * 12
    if unit in ["Month", "Months"]:
        return int(number)
    return None


def passes_filters(trial, age, sex):
    low, high = trial["min_age_months"], trial["max_age_months"]
    if low is not None and age * 12 < low:
        return False
    if high is not None and age * 12 > high:
        return False
    return trial["sex"] in ["ALL", sex]