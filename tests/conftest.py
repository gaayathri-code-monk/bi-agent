import pytest

from bi_agent import pipeline
from data.make_data import make


@pytest.fixture(scope="session")
def loaded(tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    make(folder / "raw.csv")
    return pipeline.load(str(folder / "raw.csv"), str(folder / "rejects.csv"))
