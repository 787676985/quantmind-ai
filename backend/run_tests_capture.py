import sys
import io
import pytest

old_stdout = sys.stdout
old_stderr = sys.stderr
sys.stdout = captured = io.StringIO()
sys.stderr = captured

args = [
    "app/tests/test_strategy.py",
    "app/tests/test_backtest.py",
    "app/tests/test_strategy_api.py",
    "-v",
    "--tb=short",
]
exit_code = pytest.main(args)

sys.stdout = old_stdout
sys.stderr = old_stderr

output = captured.getvalue()
with open("pytest_capture_output.txt", "w", encoding="utf-8") as f:
    f.write(output)
    f.write(f"\nEXIT_CODE={exit_code}\n")

print(f"EXIT_CODE={exit_code}")
