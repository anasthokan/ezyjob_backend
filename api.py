"""Compatibility import for Job Discovery tests and scripts.

The FastAPI application lives in ``discovery_api`` after the merge into
ezyjob_backend. Older tests still do ``from api import ...``.
"""

from discovery_api import *  # noqa: F403
from discovery_api import app  # noqa: F401
