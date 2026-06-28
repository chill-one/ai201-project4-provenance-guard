import os
import tempfile
from contextlib import contextmanager

from provenance_guard import create_app


@contextmanager
def test_client(rate_limits_enabled=False):
    tempdir = tempfile.TemporaryDirectory()
    try:
        app = create_app(
            {
                "TESTING": True,
                "DATABASE": os.path.join(tempdir.name, "test.sqlite"),
                "GROQ_API_KEY": "",
                "RATELIMIT_ENABLED": rate_limits_enabled,
            }
        )
        yield app.test_client()
    finally:
        tempdir.cleanup()


def submit_text(client, creator_id="creator-1", content=None):
    if content is None:
        content = (
            "I wrote this draft after walking home from class and changing the "
            "last paragraph twice because the first ending sounded too stiff."
        )
    return client.post(
        "/submit",
        json={
            "creator_id": creator_id,
            "title": "Test Submission",
            "content": content,
        },
    )
