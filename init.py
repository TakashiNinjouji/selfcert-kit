# SPDX-License-Identifier: Apache-2.0
"""Copy the kit templates into a project without overwriting its files.

Usage: python kit/init.py --target PATH --project NAME --maintainer LOGIN
"""
import argparse
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent / 'templates'


def init(target, project, maintainer):
    """Return (created, skipped) lists of paths relative to the target."""
    target = Path(target)
    created, skipped = [], []
    for source in sorted(p for p in TEMPLATES.rglob('*') if p.is_file()):
        relative = source.relative_to(TEMPLATES)
        destination = target / relative
        if destination.exists():
            skipped.append(relative.as_posix())
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text().replace('{{PROJECT}}', project).replace('{{MAINTAINER}}', maintainer)
        destination.write_text(text)
        created.append(relative.as_posix())
    return created, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--target', default='.', help='Project root (default: current directory)')
    parser.add_argument('--project', required=True, help='Project name used in the templates')
    parser.add_argument('--maintainer', required=True, help='GitHub login of the authorized reviewer')
    args = parser.parse_args(argv)
    if not Path(args.target).is_dir():
        sys.exit('Target directory does not exist: ' + args.target)
    created, skipped = init(args.target, args.project, args.maintainer)
    for path in created:
        print('created', path)
    for path in skipped:
        print('kept existing', path)


if __name__ == '__main__':
    main()
