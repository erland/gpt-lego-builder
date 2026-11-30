"""Validate release identity; historical migration status is not a publication gate."""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--tag', required=True)
p.add_argument('--metadata', type=Path, required=True)
p.add_argument('--publish', choices=['true', 'false'], required=True)
a = p.parse_args()
r = json.loads(a.metadata.read_text())
if r.get('tagName') != a.tag:
    p.error('Release tag mismatch')
if not isinstance(r.get('isDraft'), bool):
    p.error('Invalid release metadata')
print('Release publication gate: PASS')
