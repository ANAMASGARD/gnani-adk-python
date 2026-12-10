from pathlib import Path
from runpy import run_path


async def test_runner_request():
    smoke = run_path(str(Path(__file__).parents[1] / "scripts/consumer.py"))["smoke"]
    await smoke()
