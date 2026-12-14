#!/usr/bin/env python3
"""Build localized landing pages, translated articles, indexes, and sitemap."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for name in ("build_site.py", "build_blog_translations.py", "build_blog_index.py", "build_sitemap.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / name)], check=True, cwd=ROOT)
