import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import engine, Base
from app import models
from sqlalchemy import text

print("Creating database tables if not existing...")
Base.metadata.create_all(bind=engine)

with engine.connect() as conn:
    res = conn.execute(text("SHOW COLUMNS FROM users LIKE 'is_email_verified'"))
    if res.fetchone() is None:
        conn.execute(text("ALTER TABLE users ADD COLUMN is_email_verified BOOLEAN DEFAULT FALSE"))
        conn.commit()
        print("Successfully added is_email_verified column to users table.")
    else:
        print("Column is_email_verified already exists in users table.")

print("Migration verified successfully!")

