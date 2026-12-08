"""Vercel entrypoint.

Vercel's Python runtime imports this module and looks for a class named ``handler`` that subclasses
BaseHTTPRequestHandler; it constructs one per request with an in-memory socket. The whole site already speaks that
protocol, so the entrypoint only has to put the project root on sys.path and re-export the class.

Nothing here is Vercel-specific inside server.py: the same file runs under `python3 server.py` locally.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from server import Handler as handler  # noqa: E402  (path setup has to happen first)
