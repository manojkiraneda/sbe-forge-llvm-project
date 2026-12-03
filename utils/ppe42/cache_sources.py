#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Invalidate restored Ninja outputs only for tracked source content changes."""
import json
import os
from pathlib import Path
import subprocess
import sys

STATE = '.ppe42-source-index.json'
PENDING = '.ppe42-source-index.pending.json'


def prepare(source, build):
    source, build = Path(source).resolve(), Path(build).resolve()
    # Index object IDs work with shallow checkouts: no previous Git commit
    # needs to be fetched, and directory/file timestamp changes are irrelevant.
    records = subprocess.check_output(
        ['git', '-C', str(source), 'ls-files', '--stage', '-z'])
    current = {}
    for record in records.split(b'\0'):
        if not record:
            continue
        metadata, path = record.split(b'\t', 1)
        mode, oid, stage = metadata.split()
        if stage != b'0':
            raise RuntimeError('Cannot build from an unresolved Git index')
        if mode != b'160000':  # Submodule directories are not compiler inputs.
            current[os.fsdecode(path)] = mode.decode() + ':' + oid.decode()
    build.mkdir(parents=True, exist_ok=True)
    try:
        previous = json.loads((build / STATE).read_text())
        if not isinstance(previous, dict):
            previous = {}
    except (FileNotFoundError, ValueError):
        previous = {}
    changed = 0
    if (build / 'build.ninja').exists():
        for name, oid in current.items():
            path = source / name
            if previous.get(name) != oid and path.is_file():
                # A restored object may be newer than this job's checkout,
                # especially after a long dependency installation. Ninja alone
                # cannot distinguish that object from one built from this PR.
                path.touch()
                changed += 1
    (build / PENDING).write_text(json.dumps(current, sort_keys=True))
    print(f'Restored build: refreshed {changed} changed source file timestamps')
    return changed


if __name__ == '__main__':
    prepare(*sys.argv[1:])
