"""Connects Alembic to this project's database and models."""
from alembic import context

import models  # noqa: F401  (loads the tables so Alembic can see them)
from database import Base, engine

if context.is_offline_mode():
    raise SystemExit("Offline mode is not set up. Run Alembic without --sql.")

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
