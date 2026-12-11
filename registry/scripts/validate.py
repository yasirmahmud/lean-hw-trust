#!/usr/bin/env python3
"""Validate public registry data without dependencies or network access."""
import csv
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

FIELDS = ['key', 'short_name', 'year', 'kind', 'venue_or_status', 'layer', 'trust_surface', 'llm_assisted', 'audited', 'repo_url', 'lean_version_if_known', 'one_line_summary', 'evidence_for_classification', 'verifiedurl', 'profile']
LAYERS = {'compiler-ir', 'gate-arith', 'isa-memory', 'rtl-hdl', 'security-zk'}


def validate(path):
    errors, seen = [], set()
    with path.open(newline='', encoding='utf-8') as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != FIELDS:
            errors.append('Header must be: ' + ','.join(FIELDS))
        count = 0
        for line, row in enumerate(reader, 2):
            count += 1
            def error(message):
                errors.append('row {}: {}'.format(line, message))
            if None in row or any(v is None for v in row.values()):
                error('wrong field count'); continue
            key = row.get('key', '')
            if not re.fullmatch(r'[a-z][a-z0-9_-]+', key) or key in seen:
                error('invalid or duplicate key')
            seen.add(key)
            for field in ('short_name', 'one_line_summary', 'evidence_for_classification', 'verifiedurl'):
                if not row.get(field, '').strip(): error('missing ' + field)
            if not re.fullmatch(r'20\d{2}', row.get('year', '')): error('invalid year')
            if row.get('kind') not in {'paper', 'preprint', 'repo'}: error('invalid kind')
            if row.get('layer') not in LAYERS: error('invalid layer')
            if row.get('trust_surface') not in {'kernel-only', 'verified-checker', 'unverified-frontend', 'native-eval-axiomatic'}: error('invalid trust_surface')
            for field in ('llm_assisted', 'audited'):
                if row.get(field) not in {'yes', 'no'}: error('invalid ' + field)
            for field in ('repo_url', 'verifiedurl'):
                value = row.get(field, '')
                url = urlparse(value)
                if value and (url.scheme not in ('https', 'http') or not url.netloc): error('invalid ' + field)
            profile = row.get('profile', '')
            if profile and not re.fullmatch(r'(?:C[0-3](?:-C[0-3])?|--)/[MTA](?: \(model\))?', profile): error('invalid profile')
            if re.fullmatch(r'C[0-3]-C[0-3]/[MTA]', profile) and int(profile[1]) > int(profile[4]): error('reversed profile range')
            if any(ord(c) < 32 and c not in '\t\n\r' for v in row.values() for c in v): error('control character')
    if count == 0: errors.append('registry is empty')
    return count, errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'works.csv'
    count, errors = validate(path)
    for error in errors: print(error, file=sys.stderr)
    if not errors: print('Validated {} works.'.format(count))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
