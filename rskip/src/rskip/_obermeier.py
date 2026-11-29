"""Adapter: expose the obermeier2020 package as importable from our project.

Importing this module inserts `obermeier2020/src` onto `sys.path` so that
`from nlkda.models.nn import NeuralNetwork` works in downstream code.
"""
import pathlib
import sys

_OB = pathlib.Path(__file__).resolve().parents[3] / "obermeier2020" / "src"
if str(_OB) not in sys.path:
    sys.path.insert(0, str(_OB))
