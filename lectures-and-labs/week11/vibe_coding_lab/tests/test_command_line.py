"""Tests for the part of SPEC.md the first 9 tests never check: the command line."""
import subprocess
import sys
from pathlib import Path

TODO = Path(__file__).resolve().parent.parent / "todo.py"


def run(folder, *words):
    """Run todo.py in folder, as if typed in a terminal, and return what it printed."""
    finished = subprocess.run([sys.executable, str(TODO), *words], cwd=folder,
                              capture_output=True, text=True, timeout=10)
    return finished.stdout + finished.stderr


def test_a_task_added_by_one_run_is_listed_by_the_next(tmp_path):
    run(tmp_path, "add", "Revise Java", "--priority", "high", "--due", "2026-12-01")
    assert "Revise Java" in run(tmp_path, "list")


def test_the_priority_urgent_is_refused_on_the_command_line(tmp_path):
    run(tmp_path, "add", "Revise Java")
    run(tmp_path, "add", "Panic", "--priority", "urgent")
    listing = run(tmp_path, "list")
    assert "Revise Java" in listing
    assert "Panic" not in listing