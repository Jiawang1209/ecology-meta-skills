#!/usr/bin/env python3
"""Offline supplement member inventory and source-replay verification."""

import argparse
import json
from pathlib import Path
import sys

from content_inventory import DEFAULT_LIMITS, inventory, validate
from attachment_readers import read_contents, validate_readings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    command = sub.add_parser('inventory')
    command.add_argument('registry', type=Path)
    command.add_argument('--content-version', choices=('1.0', '1.1'), default='1.0',
                         help='1.0 preserves historical replay; explicit 1.1 is recommended for strict ZIP parent integrity')
    command.add_argument('--out', type=Path, required=True)
    for key, default in DEFAULT_LIMITS.items():
        command.add_argument('--'+key.replace('_', '-'), type=int, default=default)
    command = sub.add_parser('validate')
    command.add_argument('contents', type=Path)
    command = sub.add_parser('read')
    command.add_argument('contents', type=Path)
    command.add_argument('--out', type=Path, required=True)
    command.add_argument('--reading-version', choices=('1.0', '1.1'), default='1.0')
    command.add_argument('--reader-options', type=json.loads, help='Explicit JSON object, reading 1.1 only')
    command.add_argument('--delimited-limits', type=json.loads, help='CSV/TSV backend budget JSON, reading 1.1 only')
    command.add_argument('--xlsx-limits', type=json.loads, help='Restricted XLSX backend budget JSON, reading 1.1 only')
    command = sub.add_parser('validate-readings')
    command.add_argument('readings', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'inventory':
            path = inventory(args.registry, args.out, content_version=args.content_version, **{key: getattr(args, key) for key in DEFAULT_LIMITS})
            data = validate(path)
            print(str(path)+': '+str(len(data['nodes']))+' verified inventory nodes; documents remain unread.')
        elif args.command == 'read':
            path = read_contents(args.contents, args.out, reading_version=args.reading_version, reader_options=args.reader_options, delimited_limits=args.delimited_limits, xlsx_limits=args.xlsx_limits)
            print(str(path)+': portable physical attachment readings; scientific classification not performed.')
        elif args.command == 'validate-readings':
            report = validate_readings(args.readings)
            if not report['validated']:
                print('NOT VALIDATED: source inventory verified; document replay unavailable, failed or backend changed.', file=sys.stderr)
                return 1
            print('VALID source-replayed physical readings; scope limitations and unreviewed status remain.')
        else:
            data = validate(args.contents)
            print('VALID offline source-replayed inventory; '+str(len(data['nodes']))+' nodes; scientific contents remain unparsed.')
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: '+str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
