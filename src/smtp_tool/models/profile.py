from datetime import UTC, datetime

from sqlalchemy import String, Text
from flask import current_app
from sqlalchemy.orm import Mapped, mapped_column

from smtp_tool.models import db


class Profile(db.Model):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    server: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(nullable=False)
    use_tls: Mapped[bool] = mapped_column(nullable=False)
    use_ssl: Mapped[bool] = mapped_column(nullable=False)
    no_tls_verify: Mapped[bool] = mapped_column(default=False, nullable=False)
    username: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    _password: Mapped[str] = mapped_column("password", Text, default="", nullable=False)

    @property
    def password(self) -> str:
        if not self._password:
            return ""
        return current_app.extensions["credential_cipher"].decrypt(self._password.encode("ascii")).decode("utf-8")

    @password.setter
    def password(self, value: str) -> None:
        self._password = current_app.extensions["credential_cipher"].encrypt(value.encode("utf-8")).decode("ascii") if value else ""
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False)
