from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Cria as tabelas caso ainda não existam e garante o administrador inicial."""
    from app import models  # noqa: F401
    from app.auth import hash_password

    Base.metadata.create_all(bind=engine)

    settings = get_settings()
    with SessionLocal() as db:
        existing_admin = db.query(models.Admin).first()
        if not existing_admin:
            admin = models.Admin(
                nome=settings.initial_admin_name,
                username=settings.initial_admin_username,
                email=settings.initial_admin_email,
                password_hash=hash_password(settings.initial_admin_password),
                is_active=True,
                receive_reports=True,
            )
            db.add(admin)
            db.commit()
