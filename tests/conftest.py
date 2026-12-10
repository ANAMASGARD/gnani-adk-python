import asyncio

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--live", action="store_true", help="Allow billable Gnani API calls"
    )


def pytest_collection_modifyitems(config, items):
    if not config.getoption("--live"):
        for item in items:
            if "live" in item.keywords:
                item.add_marker(
                    pytest.mark.skip(reason="requires --live and GNANI_API_KEY")
                )


@pytest.fixture(autouse=True)
async def pace_live_calls(request):
    if request.node.get_closest_marker("live"):
        await asyncio.sleep(2)
