import pandas as pd
import pytest

from app import create_app


@pytest.fixture()
def sample_csv(tmp_path):
    frame = pd.DataFrame([
        {
            "Title": "Ocean Signal", "Genre": "Drama, Mystery", "Tags": "island, secret",
            "Languages": "English", "Series or Movie": "Movie", "Country": "United States",
            "Runtime": "1-2 hour", "View Rating": "PG-13", "Director": "A. Director", "Actors": "Actor One, Actor Two",
            "IMDb Score": 8.2, "IMDb Votes": 1200, "Release Date": "12-Dec-20",
            "Netflix Release Date": "3/4/2021", "Summary": "A hidden signal reaches an island community.",
            "Netflix Link": "https://www.netflix.com/title/1", "Image": None,
            "TMDb Trailer": None,
        },
        {
            "Title": "Island Secrets", "Genre": "Drama, Mystery", "Tags": "island, mystery",
            "Languages": "English", "Series or Movie": "Series", "Country": "United States",
            "Runtime": "1-2 hour", "View Rating": "TV-14", "Director": "A. Director", "Actors": "Actor One, Actor Three",
            "IMDb Score": 7.9, "IMDb Votes": 900, "Release Date": "2-Jan-19",
            "Netflix Release Date": "3/5/2021", "Summary": "A mystery unfolds in a remote island community.",
            "Netflix Link": "https://www.netflix.com/title/2", "Image": None,
            "TMDb Trailer": None,
        },
        {
            "Title": "City Kitchen", "Genre": "Comedy", "Tags": "food, family",
            "Languages": "Hindi", "Series or Movie": "Movie", "Country": "India",
            "Runtime": "1-2 hour", "View Rating": "PG", "Director": "B. Director", "Actors": "Actor Four",
            "IMDb Score": 6.5, "IMDb Votes": 400, "Release Date": "1-Jan-18",
            "Netflix Release Date": "3/6/2021", "Summary": "A family opens a busy city restaurant.",
            "Netflix Link": "https://www.netflix.com/title/3", "Image": None,
            "TMDb Trailer": None,
        },
    ])
    path = tmp_path / "sample.csv"
    frame.to_csv(path, index=False)
    return path


@pytest.fixture()
def app(sample_csv):
    class TestConfig:
        TESTING = True
        SECRET_KEY = "test-key"
        DATASET_PATH = str(sample_csv)
        ITEMS_PER_PAGE = 2
        MAX_ITEMS_PER_PAGE = 100
        DEBUG = False
        LOG_LEVEL = "CRITICAL"

    return create_app(TestConfig)


@pytest.fixture()
def client(app):
    return app.test_client()
