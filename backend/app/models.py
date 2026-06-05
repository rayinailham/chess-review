import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pgn: Mapped[str] = mapped_column(Text)
    pov: Mapped[str] = mapped_column(String(5))
    level: Mapped[str] = mapped_column(String(20), default="intermediate")
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    opening: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    moves: Mapped[list["MoveAnalysis"]] = relationship(back_populates="review", cascade="all, delete-orphan")


class MoveAnalysis(Base):
    __tablename__ = "move_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("reviews.id", ondelete="CASCADE"), index=True)
    ply: Mapped[int] = mapped_column(Integer, index=True)
    move_number: Mapped[int] = mapped_column(Integer)
    color: Mapped[str] = mapped_column(String(5))
    san: Mapped[str] = mapped_column(String(32))
    uci: Mapped[str] = mapped_column(String(8))
    fen_before: Mapped[str] = mapped_column(Text)
    fen_after: Mapped[str] = mapped_column(Text)
    phase: Mapped[str] = mapped_column(String(20))
    label: Mapped[str | None] = mapped_column(String(20), nullable=True)
    eval_cp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    best_eval_cp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    loss_cp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    best_lines: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)

    review: Mapped[Review] = relationship(back_populates="moves")
