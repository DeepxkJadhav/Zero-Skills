# Copyright (c) 2026 Deepak Sitaram Jadhav. All Rights Reserved.
# Unauthorized copying, modification, or distribution is strictly prohibited. See LICENSE.

"""Module entrypoint for `python -m zero_skills`."""

import sys

from zero_skills.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
