import os

import pytest
from sqlalchemy import create_engine, make_url, text

TEST_DATABASE_URL = "postgresql+psycopg://twiggy:twiggy@localhost:5434/twiggy_test"

os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = "test-secret-that-is-at-least-32-characters"


@pytest.fixture(scope="session", autouse=True)
def database():
    from alembic import command
    from alembic.config import Config

    from app.core.db import SessionLocal, engine
    from scripts.seed import seed

    assert engine.url.database == "twiggy_test"

    server = create_engine(
        make_url(TEST_DATABASE_URL).set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with server.connect() as connection:
        connection.execute(text("DROP DATABASE IF EXISTS twiggy_test WITH (FORCE)"))
        connection.execute(text("CREATE DATABASE twiggy_test"))

    command.upgrade(Config("alembic.ini"), "head")
    with SessionLocal.begin() as session:
        seed(session)


@pytest.fixture
def session():
    from app.core.db import SessionLocal

    with SessionLocal() as session:
        yield session
