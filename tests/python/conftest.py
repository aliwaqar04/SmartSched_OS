"""Pytest harness: tests the C engine through the visualizer's Python bridge."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "visualizer")))
