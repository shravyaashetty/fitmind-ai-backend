
from sqlalchemy import text

from app.core.database import engine


try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT VERSION()"))
        version = result.scalar_one()

        print("Database connection successful!")
        print("MySQL Version:", version)

except Exception as error:
    print("Database connection failed!")
    print("Error:", error)
