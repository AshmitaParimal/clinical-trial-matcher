from filters import convert_age_to_months, passes_filters

ADULT = {"min_age_months": 216, "max_age_months": 780, "sex": "ALL"}


def test_age_conversion():
    assert convert_age_to_months("20 Years") == 240
    assert convert_age_to_months("1 Year") == 12
    assert convert_age_to_months("3 Months") == 3
    assert convert_age_to_months(None) is None


def test_age_limits():
    assert passes_filters(ADULT, 45, "FEMALE")
    assert not passes_filters(ADULT, 10, "FEMALE")
    assert not passes_filters(ADULT, 70, "FEMALE")


def test_missing_limits():
    trial = {"min_age_months": None, "max_age_months": None, "sex": "ALL"}
    assert passes_filters(trial, 5, "MALE")


def test_sex_filter():
    trial = {**ADULT, "sex": "FEMALE"}
    assert not passes_filters(trial, 45, "MALE")