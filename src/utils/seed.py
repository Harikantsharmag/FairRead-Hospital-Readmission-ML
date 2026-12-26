"""Fix random seeds (SPEC-7).

On one computer, repeated runs give identical results. A different computer can
still change XGBoost's scores slightly, see src/evaluation/stability.py.
"""
import random

import numpy as np


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
