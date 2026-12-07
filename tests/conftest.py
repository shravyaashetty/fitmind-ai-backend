
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app


@pytest.fixture
def db_session():
    """
    Create a clean test database for each test.
    """

    engine = create_engine(
        settings.TEST_DATABASE_URL,
        pool_pre_ping=True
    )

    # Reset only the test database
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False
    )

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()

        # Clean up test database tables
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    """
    Create FastAPI test client using test database.
    """

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
