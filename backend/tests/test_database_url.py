import pytest

from app.database import resolve_database_url


@pytest.mark.parametrize("sslmode", ["require", "verify-ca", "verify-full"])
def test_remote_postgresql_requires_supported_tls_mode(sslmode):
    url = resolve_database_url(
        f"postgresql://user:password@db.example.invalid/app?sslmode={sslmode}"
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == sslmode


@pytest.mark.parametrize("sslmode", [None, "disable", "prefer", "allow"])
def test_remote_postgresql_rejects_missing_or_weak_tls_mode(sslmode):
    query = f"?sslmode={sslmode}" if sslmode else ""

    with pytest.raises(ValueError, match="requires sslmode"):
        resolve_database_url(
            f"postgresql://user:password@db.example.invalid/app{query}"
        )


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "::1"])
def test_local_postgresql_can_be_used_without_tls_for_development(host):
    authority_host = f"[{host}]" if ":" in host else host
    url = resolve_database_url(f"postgresql://user:password@{authority_host}/app")

    assert url.drivername == "postgresql+psycopg"


def test_sqlite_url_remains_supported():
    assert resolve_database_url("sqlite:///./govan.db").drivername == "sqlite"
