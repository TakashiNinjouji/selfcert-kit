# SPDX-License-Identifier: Apache-2.0
"""Generate the Gemara Control Catalog from the checklist index.

Run with --check to confirm that the committed catalog is current.
"""
import argparse
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
GUIDANCE = KIT / 'guidance' / 'openchain-checklists.json'
CATALOG = KIT / 'controls' / 'openchain-checklist-controls.json'
GROUP = {'id': 'project', 'title': 'Project',
         'description': 'Supplied software and the program that governs it'}


def build(guidance):
    controls = []
    for item in guidance['items']:
        controls.append({
            'id': item['id'],
            'title': item['summary'],
            'objective': item['instruction'],
            'group': GROUP['id'],
            'state': 'Active',
            'assessment-requirements': [{
                'id': item['id'] + '-01',
                'text': item['instruction'],
                'applicability': [GROUP['id']],
                'state': 'Active',
            }],
        })
    return {
        'metadata': {
            'id': 'OPENCHAIN-SELFCERT',
            'type': 'ControlCatalog',
            'gemara-version': '1.6.0',
            'description': ('One control per question of the OpenChain ISO/IEC 5230 and ISO/IEC 18974 '
                            'self-certification checklists. Paraphrased; the official checklists remain authoritative.'),
            'author': {'id': 'selfcert-kit', 'name': 'selfcert-example contributors', 'type': 'Human'},
            'applicability-groups': [GROUP],
        },
        'title': 'OpenChain self-certification checklist controls',
        'groups': [GROUP],
        'controls': controls,
    }


def render():
    return json.dumps(build(json.loads(GUIDANCE.read_text())), indent=2) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    text = render()
    if args.check:
        if CATALOG.read_text() != text:
            sys.exit('Catalog is stale; run python kit/evaluate/catalog.py')
        return
    CATALOG.write_text(text)


if __name__ == '__main__':
    main()
