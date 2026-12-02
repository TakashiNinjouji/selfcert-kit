# SPDX-License-Identifier: Apache-2.0
"""Calendar checks on reported completion dates for two OpenChain questions."""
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
    evidence = 'Dated, completed program conformance review records for ISO/IEC ' + standard
    if standard == '5230':
        evidence += ', including at least two distinct completion dates to check cadence'
    checks = {}
    if standard == '5230':
        intervals = zip(dates, dates[1:])
        if len(dates) < 2 or issue:
            checks['observedIntervals'] = 'UNKNOWN'
        elif any(later > shift_months(earlier, 18) for earlier, later in intervals):
            checks['observedIntervals'] = 'FAIL'
        else:
            checks['observedIntervals'] = 'PASS'
        checks['currentInterval'] = (
            'UNKNOWN' if not dates or issue
            else 'PASS' if as_of <= shift_months(dates[-1], 18) else 'FAIL'
        )
    else:
        checks['latestWithin18Months'] = (
            'UNKNOWN' if not dates or issue
            else 'PASS' if dates[-1] >= shift_months(as_of, -18) else 'FAIL'
        )

    issues = []
    if issue:
        issues.append(issue)
    if not dates:
        issues.append('No completed review date for this standard')
    elif standard == '5230' and len(dates) < 2:
        issues.append('At least two distinct completed dates are needed to check recurring intervals')
    if 'FAIL' in checks.values():
        issues.append('Observed review schedule exceeds the 18-month condition')
    return {
        'reference': reference,
        'asOf': as_of.isoformat(),
        'completedDates': [d.isoformat() for d in dates],
        'status': 'FAIL' if 'FAIL' in checks.values() else 'UNKNOWN' if 'UNKNOWN' in checks.values() else 'PASS',
        'checks': checks,
        'evidenceNeeded': evidence,
        'issues': issues,
        'humanReview': 'Confirm record authenticity, review scope and substance, and completeness of the history.',
    }
