# SPDX-License-Identifier: Apache-2.0
"""Calendar checks on reported completion dates for two OpenChain questions.

Both questions use the same rule: the latest completed program conformance
review for the standard falls within the 18 calendar months before the
evaluation date. This follows ISO/IEC 18974 Q35 and the verification
material shared by both standards, which asks for a document affirming
conformance within the past 18 months. A first declaration therefore needs
one completed review. Recurring intervals are not checked.
"""
from calendar import monthrange
from datetime import date

QUESTIONS = {
    'OC-5230-34': ('5230', 'OpenChain 5230:2020, section 6, Q34'),
    'OC-18974-35': ('18974', 'OpenChain 18974:2023, section 4.4.2, Q35'),
}


def shift_months(value, months):
    year, month = divmod(value.year * 12 + value.month - 1 + months, 12)
    if year < date.min.year:
        return date.min
    if year > date.max.year:
        return date.max
    month += 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


def check_dates(item_id, records, as_of):
    standard, reference = QUESTIONS[item_id]
    dates = set()
    issue = None
    if not isinstance(records, list):
        issue = 'The completed review history is missing or malformed'
        records = []
    for record in records:
        if not isinstance(record, dict):
            issue = 'A review history entry is malformed'
            continue
        if str(record.get('standard')) != standard or record.get('status') != 'completed':
            continue
        try:
            raw = record.get('reviewedAt')
            completed = date.fromisoformat(raw)
            if completed.isoformat() != raw or completed > as_of:
                raise ValueError('Invalid calendar date')
        except (TypeError, ValueError):
            issue = 'A completed record has a missing, invalid or future completion date'
        else:
            dates.add(completed)

    dates = sorted(dates)
    checks = {
        'latestWithin18Months': (
            'UNKNOWN' if not dates or issue
            else 'PASS' if dates[-1] >= shift_months(as_of, -18) else 'FAIL'
        ),
    }

    issues = []
    if issue:
        issues.append(issue)
    if not dates:
        issues.append('No completed review date for this standard')
    if 'FAIL' in checks.values():
        issues.append('The latest completed review is older than 18 months')
    return {
        'reference': reference,
        'asOf': as_of.isoformat(),
        'completedDates': [d.isoformat() for d in dates],
        'status': 'FAIL' if 'FAIL' in checks.values() else 'UNKNOWN' if 'UNKNOWN' in checks.values() else 'PASS',
        'checks': checks,
        'evidenceNeeded': 'A dated, completed program conformance review record for ISO/IEC ' + standard,
        'issues': issues,
        'humanReview': 'Confirm record authenticity and that the review covered this standard.',
    }
