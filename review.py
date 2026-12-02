# SPDX-License-Identifier: Apache-2.0
"""Show what a checklist item needs, or record a maintainer review of it.

  python kit/review.py show OC-5230-01
  python kit/review.py record OC-5230-01 --answer yes --reviewer LOGIN \\
      --rationale "Adopted POLICY.md version 1.0"

Recording computes the SHA-256 of every evidence file the item requires.
It records the maintainer's answer and does not decide it.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'evaluate'))
import selfcert  # noqa: E402


def load(config_path):
    config = selfcert.load_config(config_path)
    root = Path(config_path).resolve().parent
    rows = {r['id']: r for r in selfcert.load_rows(config, root)}
    return config, root, rows


def show(item, config_path, conditions):
    config, root, rows = load(config_path)
    row = rows[item]
    reviews = {x['id']: x for x in selfcert.read_json(root, config['reviews'])}
    lines = [f"{row['id']} · {row['summary']} ({row['method']})", f"Instruction: {row['instruction']}", 'Evidence:']
    for path in selfcert.required_evidence(row, conditions):
        file = root / path
        lines.append(f"  {path}  {selfcert.digest(file)[:12] if file.is_file() else 'MISSING'}")
    for condition, paths in row.get('conditionalEvidence', {}).items():
        state = 'active' if conditions.get(condition) else 'inactive'
        lines.append(f"  when {condition} ({state}): {', '.join(paths)}")
    for path, fields in row.get('recordRequirements', {}).items():
        lines.append(f"  required fields in {path}: {', '.join(fields)}")
    if row['technicalChecks']:
        lines.append('Technical checks: ' + ', '.join(row['technicalChecks']))
    review = reviews.get(item, {})
    lines.append(f"Current answer: {review.get('answer')} ({review.get('reviewedAt') or 'not reviewed'})")
    return '\n'.join(lines)


def record(item, config_path, answer, reviewer, rationale, date, extra, conditions):
    config, root, rows = load(config_path)
    row = rows[item]
    reviews_path = root / config['reviews']
    reviews = json.loads(reviews_path.read_text())
    entry = next(x for x in reviews if x['id'] == item)
    if answer == 'pending':
        entry.update(answer='pending', reviewer=None, reviewedAt=None, rationale=None, evidence=[])
    else:
        if reviewer not in config.get('reviewers', []):
            raise ValueError('Reviewer is not authorized in the configuration: ' + str(reviewer))
        if not rationale or not rationale.strip():
            raise ValueError('A rationale is required')
        out = (root / config.get('output', 'output')).resolve()
        evidence = []
        for path in selfcert.required_evidence(row, conditions) + [p for p in extra if p]:
            file = (root / path).resolve()
            if (not file.is_file() or not file.is_relative_to(root) or file.is_relative_to(out)
                    or file == reviews_path.resolve()):
                raise ValueError('Not a durable repository evidence file: ' + path)
            relative = file.relative_to(root).as_posix()
            if all(e['path'] != relative for e in evidence):
                evidence.append({'path': relative, 'sha256': selfcert.digest(file)})
        entry.update(answer=answer, reviewer=reviewer, reviewedAt=date.isoformat(),
                     rationale=rationale.strip(), evidence=evidence)
    reviews_path.write_text(json.dumps(reviews, indent=2) + '\n')
    return entry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--config', default='selfcert.json')
    parser.add_argument('--condition', action='append', default=[],
                        help='Treat this condition as true, for example binaryDistributed')
    sub = parser.add_subparsers(dest='command', required=True)
    sh = sub.add_parser('show')
    sh.add_argument('item')
    rec = sub.add_parser('record')
    rec.add_argument('item')
    rec.add_argument('--answer', required=True, choices=('yes', 'no', 'pending'))
    rec.add_argument('--reviewer')
    rec.add_argument('--rationale')
    rec.add_argument('--date', type=dt.date.fromisoformat, default=dt.date.today())
    rec.add_argument('--evidence', action='append', default=[], help='Additional reviewed evidence file')
    args = parser.parse_args(argv)
    conditions = {name: True for name in args.condition}
    try:
        if args.command == 'show':
            print(show(args.item, args.config, conditions))
        else:
            entry = record(args.item, args.config, args.answer, args.reviewer, args.rationale, args.date,
                           args.evidence, conditions)
            print(json.dumps(entry, indent=2))
    except (KeyError, StopIteration):
        sys.exit('Unknown checklist item: ' + args.item)
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    main()
