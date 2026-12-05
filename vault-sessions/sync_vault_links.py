#!/usr/bin/env python3
"""
Sync vault navigation links — run after every new note or session (any topic).

Updates INDEX.md, GRAPH-VIEW.md, LINK-STRUCTURE.md, Cloud CWL indexes, and link audit.
Does not change study note bodies.

Usage:
    python sync_vault_links.py
    python sync_vault_links.py --audit-only
    python sync_vault_links.py --no-audit
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow: python vault-sessions/sync_vault_links.py (from any cwd)
_SCRIPTS = Path(__file__).resolve().parent / "_vault-scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from manage_vault_links import main  # noqa: E402

if __name__ == "__main__":
    main()