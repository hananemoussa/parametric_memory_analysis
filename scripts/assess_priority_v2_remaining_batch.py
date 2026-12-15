"""Share one pinned judge server across the two amortized methods."""
import os,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for method in os.environ.get('PRIORITY_METHODS','ga:d2l').split(':'):
 subprocess.run([sys.executable,str(root/'scripts/assess_priority_v2_remaining.py'),'--shard','0'],env=dict(os.environ,PRIORITY_METHOD=method),check=True)
