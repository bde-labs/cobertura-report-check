"""Offline Cobertura line coverage checker."""

import re
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

Identity = Tuple[str, int]
NUMBER = re.compile(r'[1-9][0-9]*\Z')
HITS = re.compile(r'(?:0|[1-9][0-9]*)\Z')
LIMIT = 1_000_000


def integer(value: str) -> int:
    """Convert decimal digits without depending on Python's digit limit."""
    result = 0
    for start in range(0, len(value), 9):
        part = value[start:start + 9]
        result = result * (10 ** len(part)) + int(part)
    return result


def parse_report(data: bytes) -> Tuple[Dict[Identity, bool], int]:
    if len(data) > LIMIT or b'<!doctype' in data.lower() or b'<!entity' in data.lower():
        raise ValueError('not a report')
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, ValueError, LookupError):
        raise ValueError('not a report') from None
    if root.tag != 'coverage':
        raise ValueError('not a report')
    lines: Dict[Identity, bool] = {}
    skipped = 0
    stack = [(root, None)]  # type: List[Tuple[ET.Element, Optional[ET.Element]]]
    while stack:
        element, owner = stack.pop()
        if element.tag == 'class':
            owner = element
        if element.tag == 'line' and owner is not None:
            filename = owner.get('filename')
            number = element.get('number', '')
            hits = element.get('hits', '')
            if not filename or not NUMBER.fullmatch(number) or not HITS.fullmatch(hits):
                skipped += 1
            else:
                identity = (filename, integer(number))
                lines[identity] = lines.get(identity, False) or hits != '0'
        stack.extend((child, owner) for child in element)
    return lines, skipped


def percent(covered: int, executable: int) -> str:
    if not executable:
        return 'undefined'
    hundredths = (covered * 10000 + executable // 2) // executable
    return f'{hundredths // 100}.{hundredths % 100:02d}'


def main() -> int:
    paths = sys.argv[1:]
    if not paths:
        print('usage: cobertura-report-check FILE [FILE ...]', file=sys.stderr)
        return 2
    lines: Dict[Identity, bool] = {}
    skipped = 0
    status = 0
    for path in paths:
        try:
            with open(path, 'rb') as report:
                data = report.read(LIMIT + 1)
        except (OSError, ValueError):
            print(f'{path}: cannot read', file=sys.stderr)
            if status == 0:
                status = 2
            continue
        try:
            report_lines, report_skipped = parse_report(data)
        except ValueError:
            print(f'{path}: not a Cobertura XML report', file=sys.stderr)
            status = 1
            continue
        skipped += report_skipped
        for identity, covered in report_lines.items():
            lines[identity] = lines.get(identity, False) or covered
    if status:
        return status
    executable = len(lines)
    covered = sum(lines.values())
    print(f'files: {len(paths)}\nexecutable: {executable}\ncovered: {covered}\n'
          f'percent: {percent(covered, executable)}\nskipped-lines: {skipped}')
    return 0
