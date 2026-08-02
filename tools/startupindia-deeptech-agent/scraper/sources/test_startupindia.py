"""ponytail: smallest check that _normalise doesn't drift from the live API shape."""
from scraper.sources.startupindia import _normalise


def test_normalise():
    raw = {
        "id": "abc123",
        "name": "Example Deep Tech Pvt Ltd",
        "dippCertified": True,
        "dippNumber": "DIPP123456",
        "state": "Karnataka",
        "city": "Bengaluru",
        "sectors": ["Machine Learning"],
        "industries": ["Analytics"],
        "stages": ["EarlyTraction"],
        "registeredOn": 1234567890,
    }
    item = _normalise(raw)
    assert item["name"] == "Example Deep Tech Pvt Ltd"
    assert item["url"] == "https://www.startupindia.gov.in/content/sih/en/profile.Startup.abc123.html"
    assert item["dpiit_recognised"] is True
    assert item["sectors"] == ["Machine Learning"]
    print("ok")


if __name__ == "__main__":
    test_normalise()
