from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

# Make sure all models are imported so Base.metadata is fully populated
# before autogenerate compares it against the live database.
import app.models  # noqa: F401
from app.core.config import settings
from app.db.session import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    # Read the URL directly from settings, NOT from config.get_main_option().
    # alembic.ini's [alembic] sqlalchemy.url is left as an unused
    # placeholder — Alembic's Config object stores values through Python's
    # configparser, whose default interpolation treats a bare '%' as the
    # start of a %(name)s substitution. A correctly percent-encoded
    # password (e.g. '@' -> '%40', see app/core/config.py) contains exactly
    # that character, so routing it through config.set_main_option()/
    # get_main_option() raises "invalid interpolation syntax" — reading the
    # URL straight from settings sidesteps configparser entirely.
    context.configure(url=settings.SYNC_DATABASE_URL, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Same reasoning as above: build the engine directly from the URL
    # rather than via engine_from_config(config.get_section(...)), which
    # would round-trip the URL through the same configparser interpolation
    # and hit the same crash on a percent-encoded password.
    connectable = create_engine(settings.SYNC_DATABASE_URL, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
