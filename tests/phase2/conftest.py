import os

import pytest


@pytest.fixture(scope="session")
def spark():
    if os.environ.get("RUN_SPARK_TESTS") != "1":
        pytest.skip(
            "Set RUN_SPARK_TESTS=1 with the silver extra and a supported Java runtime"
        )
    from src.silver.runtime import local_session

    session = local_session()
    yield session
    session.stop()
