#!/usr/bin/env python3
"""Discover, fetch and register supplements without parsing scientific contents."""

import argparse
import sys
from pathlib import Path

from supplement_registry import discover, fetch, validate


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('discover');p.add_argument('paper',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--offline',action='store_true')
    p.add_argument('--supplement-version',choices=('1.0','1.1'),default='1.0')
    p=sub.add_parser('fetch');p.add_argument('registry',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--max-bytes',type=int,default=64*1024*1024);p.add_argument('--id',action='append');p.add_argument('--timeout',type=int,default=45)
    p=sub.add_parser('validate');p.add_argument('registry',type=Path)
    args=parser.parse_args()
    try:
        if args.command=='discover':path=discover(args.paper.resolve(),args.out,args.offline,supplement_version=args.supplement_version)
        elif args.command=='fetch':path=fetch(args.registry.resolve(),args.out,args.max_bytes,args.id,args.timeout)
        else:
            d=validate(args.registry.resolve());print('VALID offline ledger; contents remain unparsed. Records: '+str(len(d['records'])));return 0
        d=validate(path);print(str(path)+': '+str(len(d['records']))+' candidates; '+str(sum(r['status']=='downloaded' for r in d['records']))+' verified file downloads; content unparsed.')
    except (OSError,ValueError,TypeError,KeyError) as exc:print('ERROR: '+str(exc),file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
