from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Relatorio(Base):
    """Registro mensal de atividade de serviço de campo."""

    __tablename__ = "relatorios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    mes: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    ano: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    saiu_no_campo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    horas: Mapped[str] = mapped_column(String(10), nullable=False, default="00:00")
    estudos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    modalidade: Mapped[str] = mapped_column(String(60), nullable=False, default="Publicador", index=True)
    observacoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class Admin(Base):
    """Usuários administradores com acesso ao backoffice e recebimento de relatórios por e-mail."""

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    receive_reports: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class EmailLog(Base):
    """Histórico de envios de relatórios consolidados por e-mail."""

    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mes: Mapped[str] = mapped_column(String(30), nullable=False)
    ano: Mapped[str] = mapped_column(String(4), nullable=False)
    recipients: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
