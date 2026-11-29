"""Run a command, then write its wall time and peak RSS to a file (for hosts without GNU time).
Usage: python rss_time.py OUTFILE cmd [args ...]"""
import resource
import subprocess
import sys
import time

t = time.perf_counter()
rc = subprocess.run(sys.argv[2:]).returncode
with open(sys.argv[1], "w") as f:
    f.write(f"elapsed_s {time.perf_counter() - t:.1f}\n")
    f.write(f"max_rss_kb {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}\n")
    f.write(f"returncode {rc}\n")
sys.exit(rc)
