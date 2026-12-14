"""Sequential draft planning; never infer actual execution from planned dates."""
from datetime import date, timedelta

def build_schedule(register, start, durations):
    if type(start) is not date:
        raise ValueError("Expected start date")
    result = []
    cursor = start
    for item in register:
        code = item["boq_code"]
        days = durations.get(code)
        if type(days) is not int or days < 1:
            raise ValueError("Missing or invalid duration: " + code)
        end = cursor + timedelta(days=days-1)
        result.append(dict(boq_code=code, work=item["work"],
                           planned_start=cursor, planned_end=end,
                           actual_start=None, actual_end=None, status="draft"))
        cursor = end + timedelta(days=1)
    return result

def diary_forms(schedule):
    """Generate blank daily forms, not actual site records."""
    return [dict(boq_code=item["boq_code"], planned_work=item["work"],
                 planned_date=item["planned_start"] + timedelta(days=i),
                 actual_work=None, actual_quantity=None, weather=None,
                 personnel=None, equipment=None, evidence_ref=None,
                 status="draft")
            for item in schedule
            for i in range((item["planned_end"]-item["planned_start"]).days+1)]
