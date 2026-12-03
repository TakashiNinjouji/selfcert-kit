# SPDX-License-Identifier: Apache-2.0
"""Compare two Gemara Evaluation Logs of the checklist item by item.

  python kit/evaluate/parity.py output/gemara-checklist-evaluation.json output/pvtr-checklist-evaluation.json

The first log is the reference, written by this kit's Python evaluator.
The second is written by another evaluator, such as the selfcert-pvtr
Privateer plugin. Exit 0 when both report the same result for all 69 items
and ran the same rules for each.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import selfcert  # noqa: E402


def log_steps(log):
    """{item id: steps of its assessment} from a checklist Evaluation Log."""
    return {e['control']['entry-id']: list(e['assessment-logs'][0].get('steps', []))
            for e in log.get('evaluations', []) if e.get('assessment-logs')}


def step_differences(reference, other):
    """Items whose assessments ran different rules in the two logs."""
    a, b = log_steps(reference), log_steps(other)
    return [{'id': i, 'reference': a.get(i), 'other': b.get(i)} for i in sorted(a) if a.get(i) != b.get(i)]


def compare(reference, other):
    """Return (counts, differences) for two Evaluation Logs."""
    a, b = selfcert.log_results(reference), selfcert.log_results(other)
    ids = sorted(selfcert.EXPECTED)
    differences = [{'id': i, 'reference': a.get(i), 'other': b.get(i)} for i in ids if a.get(i) != b.get(i)]
    counts = {}
    for i in ids:
        if a.get(i) == b.get(i):
            counts[a[i]] = counts.get(a[i], 0) + 1
    return counts, differences


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reference')
    parser.add_argument('other')
    parser.add_argument('--report', help='Write the comparison as JSON')
    args = parser.parse_args(argv)
    read = lambda p: json.loads(Path(p).read_text())
    counts, differences = compare(read(args.reference), read(args.other))
    steps = step_differences(read(args.reference), read(args.other))
    report = {'reference': args.reference, 'other': args.other, 'items': len(selfcert.EXPECTED),
              'matching': sum(counts.values()), 'matchingResults': counts, 'differences': differences,
              'stepDifferences': steps}
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2) + '\n')
    for d in differences:
        print(f"{d['id']}: reference {d['reference']}, other {d['other']}")
    for d in steps[:5]:
        print(f"{d['id']} steps: reference {d['reference']}, other {d['other']}")
    print(f"{report['matching']} of {report['items']} items match", json.dumps(counts, sort_keys=True),
          f"; rules differ for {len(steps)} items")
    return 0 if not differences and not steps else 1


if __name__ == '__main__':
    sys.exit(main())
