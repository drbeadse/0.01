"""V0.06 (the research: a long run before a release): the real engine on synthetic minutes against local mock servers, for a set time,
sampling its memory every 30 seconds and reading its decision record. Not part of the test run (it takes as long as you ask).
Run: python tests/soak_engine.py [hours]   (default 1; the build machine ran 1-2 hours; on your computer 24-72 hours are worth it)
Writes tests/soak_report.json: bars decided, money-path p50/p95 seconds, memory first/last/max, failed parts. Fails over SOAK_CAP_MB (3072)."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
hours = float(sys.argv[1]) if len(sys.argv) > 1 else 1.
env = dict(os.environ, SMOKE_SOAK_S=str(int(hours * 3600)), SMOKE_PORT=os.environ.get('SMOKE_PORT', '8791'))
sys.exit(subprocess.call([sys.executable, '-X', 'utf8', os.path.join(HERE, 'smoke_engine.py')], env=env))
