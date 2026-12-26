"""Check that public repo excludes original market data and output databases."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = ['sources.sha256', 'reproduce.py', 'raw', 'results', 'HELIOS-v1.0.html']
issues = [x for x in FORBIDDEN if (ROOT / x).exists() and x != 'results']
# results/ is a local scratch directory and intentionally allowed after running demo.py.
for p in ROOT.rglob('*'):
    if not p.is_file():
        continue
    if any(part in ('raw', '.git', '__pycache__', 'results', '.venv') for part in p.relative_to(ROOT).parts):
        continue
    if p.suffix.lower() in ('.xlsx', '.xls', '.sqlite', '.sqlite3', '.db'):
        issues.append(str(p.relative_to(ROOT)))
if issues:
    sys.exit('Unsafe public artifacts: ' + ', '.join(issues))
print('Public-edition source file audit passed')
