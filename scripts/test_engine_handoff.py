"""Verify canonical Engine handoff survives distribution projection."""
import argparse
from pathlib import Path
import zipfile

p = argparse.ArgumentParser()
p.add_argument('--version', required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
bootstrap = (root/'scripts/engine_preflight.py').read_bytes()
markers = ('OBLIGATORISK ENGINE-PREFLIGHT (DEV-03)', 'FÖRE kravtolkning', 'lego-modellbyggaren-engine-V.zip', 'verifierad-extern-digest', 'Ingen omfattande konstruktionsplan före PASS', 'Ren rådgivning utan filuppgift kräver ingen Engine')
for target in ('chat','plugin','claude-project','claude-skills','opencode'):
    path = root/'dist'/f'lego-modellbyggaren-{target}-{a.version}.zip'
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        instructions = [n for n in names if n.endswith(('SKILL.md','AGENTS.md','instructions.md','START-HERE.md'))]
        assert any(all(marker in z.read(n).decode('utf-8') for marker in markers) for n in instructions), (target, instructions)
        copies = [n for n in names if n.endswith('/engine_preflight.py') and z.read(n)==bootstrap]
        assert copies, (target, 'trusted bootstrap copy missing')
    print(f'{target}: Engine handoff projection PASS')
