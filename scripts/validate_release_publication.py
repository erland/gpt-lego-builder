"""Verify release identity and require explicit MCP v2 publication authorization."""
import argparse
import json
from pathlib import Path
import yaml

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
status = yaml.safe_load((Path(__file__).resolve().parents[1] / "project-status.yaml").read_text())
if a.publish == 'true' and status['mcp_v2_development']['release_authorization'] is not True:
    p.error('MCP v2 publication is not authorized; DEV-017F acceptance remains pending')
print('Release publication gate: PASS')
