"""
Regression test for a real production bug: DATABASE_URL/SYNC_DATABASE_URL
used to be built via raw f-string concatenation, which breaks the moment a
username or password contains a URL-reserved character ('@', ':', '/',
'#', '?', '%'). A password like "Akarsh@5" produced an unparseable URL
(the embedded '@' got read as the credentials/host separator), surfacing
as `could not translate host name "5@localhost" to address`.

Fixed by building the URL via sqlalchemy.engine.URL.create(), which
percent-encodes credentials automatically (RFC 3986).
"""
from sqlalchemy.engine import make_url

from app.core.config import Settings


def test_database_url_encodes_at_sign_in_password():
    settings = Settings(POSTGRES_PASSWORD="Akarsh@5")
    url = settings.DATABASE_URL

    assert "Akarsh@5@" not in url  # the literal bug: unencoded '@' colliding with the host separator
    assert "%40" in url  # '@' percent-encoded

    parsed = make_url(url)
    assert parsed.password == "Akarsh@5"  # round-trips back to the real password
    assert parsed.host == settings.POSTGRES_HOST  # host wasn't corrupted by the password


def test_sync_database_url_encodes_at_sign_in_password():
    """Same fix, same regression risk — Alembic reads SYNC_DATABASE_URL
    independently of DATABASE_URL, both must be correct."""
    settings = Settings(POSTGRES_PASSWORD="Akarsh@5")
    url = settings.SYNC_DATABASE_URL

    parsed = make_url(url)
    assert parsed.password == "Akarsh@5"
    assert parsed.host == settings.POSTGRES_HOST
    assert parsed.drivername == "postgresql+psycopg2"


def test_database_url_encodes_other_reserved_characters():
    """Beyond '@' specifically — ':', '/', '#', '?', '%' are all URL syntax
    characters that must be encoded if they appear in a credential."""
    settings = Settings(POSTGRES_PASSWORD="p@ss:w/ord#1?100%done")
    parsed = make_url(settings.DATABASE_URL)
    assert parsed.password == "p@ss:w/ord#1?100%done"


def test_database_url_handles_special_characters_in_username_too():
    settings = Settings(POSTGRES_USER="user@domain", POSTGRES_PASSWORD="simplepass")
    parsed = make_url(settings.DATABASE_URL)
    assert parsed.username == "user@domain"


def test_database_url_unchanged_for_simple_credentials():
    """Backward-compatibility guard: normal alphanumeric credentials
    (the common case, including this repo's own dev defaults) must
    produce the exact same connection behavior as before the fix."""
    settings = Settings(
        POSTGRES_USER="yuva", POSTGRES_PASSWORD="yuva_dev_password",
        POSTGRES_HOST="localhost", POSTGRES_PORT=5432, POSTGRES_DB="yuva_ai",
    )
    parsed = make_url(settings.DATABASE_URL)
    assert parsed.username == "yuva"
    assert parsed.password == "yuva_dev_password"
    assert parsed.host == "localhost"
    assert parsed.port == 5432
    assert parsed.database == "yuva_ai"
