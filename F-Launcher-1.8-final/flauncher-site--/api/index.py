"""Vercel entrypoint.

Vercel's Python runtime looks for a top-level `app`, `application` or `handler` **defined in this file**, by
inspecting the module. A re-export is not enough — `from server import Handler as handler` builds fine but fails
the deploy with PYTHON_ENTRYPOINT_NOT_FOUND, because the name never appears as a definition here.

So the class is defined here and inherits everything: every route, header and response still lives in server.py,
which is also exactly what `python3 server.py` runs locally.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from server import Handler  # noqa: E402  (the path setup above has to run first)


class handler(Handler):
    """The site, as a Vercel serverless function."""
