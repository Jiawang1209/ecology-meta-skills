#!/usr/bin/env python3
"""Offline supplement member inventory and source-replay verification."""

import argparse
from pathlib import Path
import sys

from content_inventory import DEFAULT_LIMITS, inventory, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    command = sub.add_parser('inventory')
    command.add_argument('registry', type=Path)
    command.add_argument('--out', type=Path, required=True)
    for key, default in DEFAULT_LIMITS.items():
        command.add_argument('--'+key.replace('_', '-'), type=int, default=default)
    command = sub.add_parser('validate')
    command.add_argument('contents', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'inventory':
            path = inventory(args.registry, args.out, **{key: getattr(args, key) for key in DEFAULT_LIMITS})
            data = validate(path)
            print(str(path)+': '+str(len(data['nodes']))+' verified inventory nodes; documents remain unread.')
        else:
            data = validate(args.contents)
            print('VALID offline source-replayed inventory; '+str(len(data['nodes']))+' nodes; scientific contents remain unparsed.')
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print('ERROR: '+str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
