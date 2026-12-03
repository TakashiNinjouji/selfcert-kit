# SPDX-License-Identifier: Apache-2.0
"""Read the Gemara Guidance Catalog (L1) and generate the Control Catalog (L2) from it.

The Guidance Catalog in kit/guidance/openchain-guidance-catalog.json is the
source of the 69 checklist questions. kit/guidance/sources.json pins the
official checklists it paraphrases, because a Gemara mapping reference has
no structured field for a file digest. Run with --check to confirm that the
Control Catalog is current and that the Guidance Catalog cites the pinned
sources.
"""
import argparse
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
SOURCES = KIT / 'guidance' / 'sources.json'
GUIDANCE_CATALOG = KIT / 'guidance' / 'openchain-guidance-catalog.json'
CATALOG = KIT / 'controls' / 'openchain-checklist-controls.json'
GUIDANCE_ID = 'OPENCHAIN-SELFCERT-GUIDANCE'
CATALOG_ID = 'OPENCHAIN-SELFCERT'
GEMARA_VERSION = '1.6.0'
AUTHOR = {'id': 'selfcert-kit', 'name': 'selfcert-example contributors', 'type': 'Human'}
GROUP = {'id': 'project', 'title': 'Project',
         'description': 'Supplied software and the program that governs it'}
STANDARDS = {
    '5230': {'id': 'iso-5230', 'title': 'ISO/IEC 5230:2020 self-certification checklist',
             'description': 'OpenChain license compliance program questions'},
    '18974': {'id': 'iso-18974', 'title': 'ISO/IEC 18974:2023 self-certification checklist',
              'description': 'OpenChain security assurance program questions'},
}
GROUP_STANDARD = {v['id']: k for k, v in STANDARDS.items()}


def source_references(source):
    """The mapping references that a Guidance Catalog must give for the pinned checklists."""
    return [{
        'id': 'OPENCHAIN-' + f['standard'] + '-CHECKLIST',
        'title': STANDARDS[f['standard']]['title'],
        'version': source['commit'],
        'description': f"Official checklist, {source['license']}, SHA-256 {f['sha256']}",
        'url': f"{source['repository']}/blob/{source['commit']}/{f['path']}",
    } for f in source['files']]


def guidance_reference():
    return {'id': GUIDANCE_ID, 'title': 'OpenChain self-certification checklist guidance',
            'version': GEMARA_VERSION,
            'description': 'Gemara Guidance Catalog in kit/guidance/openchain-guidance-catalog.json'}


def read_guidance():
    """The checklist questions from the Guidance Catalog, with the pinned sources.

    Returns {'description', 'source', 'defaultMethod', 'items'}, where each
    item has id, standard, checklistOrdinal, summary and instruction.
    """
    sources = json.loads(SOURCES.read_text())
    catalog = json.loads(GUIDANCE_CATALOG.read_text())
    items = [{
        'id': g['id'],
        'standard': GROUP_STANDARD[g['group']],
        'checklistOrdinal': int(g['id'].rsplit('-', 1)[1]),
        'summary': g['title'],
        'instruction': g['objective'],
    } for g in catalog['guidelines']]
    return {'description': catalog['metadata']['description'], 'source': sources['source'],
            'defaultMethod': sources.get('defaultMethod', 'manual'), 'items': items}


def read_checklist():
    """The checklist as the evaluator reads it: L2 controls, with the standard from their L1 guideline.

    Each item has id, standard, checklistOrdinal, summary (the control title)
    and instruction (the control objective).
    """
    controls = json.loads(CATALOG.read_text())
    guidelines = {g['id']: g for g in json.loads(GUIDANCE_CATALOG.read_text())['guidelines']}
    items = []
    for c in controls['controls']:
        links = [e['reference-id'] for m in c.get('guidelines', []) if m['reference-id'] == GUIDANCE_ID
                 for e in m['entries']]
        if len(links) != 1 or links[0] not in guidelines:
            raise ValueError('Control does not name exactly one guideline: ' + c['id'])
        guideline = guidelines[links[0]]
        items.append({'id': c['id'], 'standard': GROUP_STANDARD[guideline['group']],
                      'checklistOrdinal': int(c['id'].rsplit('-', 1)[1]),
                      'summary': c['title'], 'instruction': c['objective']})
    return items


def build(guidance):
    """Gemara L2 Control Catalog: one control per question, linked to its L1 guideline."""
    controls = []
    for item in guidance['items']:
        controls.append({
            'id': item['id'],
            'title': item['summary'],
            'objective': item['instruction'],
            'group': GROUP['id'],
            'assessment-requirements': [{
                'id': item['id'] + '-01',
                'text': item['instruction'],
                'applicability': [GROUP['id']],
                'state': 'Active',
            }],
            'guidelines': [{'reference-id': GUIDANCE_ID, 'entries': [{'reference-id': item['id']}]}],
            'state': 'Active',
        })
    return {
        'metadata': {
            'id': CATALOG_ID,
            'type': 'ControlCatalog',
            'gemara-version': GEMARA_VERSION,
            'description': ('One control per question of the OpenChain ISO/IEC 5230 and ISO/IEC 18974 '
                            'self-certification checklists. Paraphrased; the official checklists remain authoritative.'),
            'author': AUTHOR,
            'mapping-references': [guidance_reference()],
            'applicability-groups': [GROUP],
        },
        'title': 'OpenChain self-certification checklist controls',
        'groups': [GROUP],
        'controls': controls,
    }


def guidance_issues(guidance):
    """Problems that would make the Guidance Catalog an unreliable source."""
    catalog = json.loads(GUIDANCE_CATALOG.read_text())
    issues = []
    if catalog['metadata'].get('mapping-references') != source_references(guidance['source']):
        issues.append('Guidance Catalog does not cite the pinned sources in sources.json')
    counts = {s: sum(x['standard'] == s for x in guidance['items']) for s in STANDARDS}
    expected = {f['standard']: f['questions'] for f in guidance['source']['files']}
    if counts != expected or len({x['id'] for x in guidance['items']}) != len(guidance['items']):
        issues.append(f'Guidance Catalog has {counts} questions, expected {expected}')
    return issues


def render():
    return json.dumps(build(read_guidance()), indent=2) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    issues = guidance_issues(read_guidance())
    if issues:
        sys.exit('; '.join(issues))
    text = render()
    if args.check:
        if not CATALOG.is_file() or CATALOG.read_text() != text:
            sys.exit('Control Catalog is stale; run python kit/evaluate/catalog.py')
        return
    CATALOG.write_text(text)


if __name__ == '__main__':
    main()
