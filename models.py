from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

def now_utc():
    return datetime.now(timezone.utc)

class Promise(Base):
    __tablename__ = "promises"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(240))
    authority: Mapped[str] = mapped_column(String(240), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    target_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_unit: Mapped[str] = mapped_column(String(80), default="")
    target_label: Mapped[str] = mapped_column(String(240), default="")
    deadline: Mapped[str] = mapped_column(String(20), default="")
    baseline_date: Mapped[str] = mapped_column(String(20), default="")
    baseline_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    indicators = relationship("Indicator", back_populates="promise", cascade="all, delete-orphan")
    evidence = relationship("Evidence", back_populates="promise", cascade="all, delete-orphan")

class Indicator(Base):
    __tablename__ = "indicators"
    id: Mapped[int] = mapped_column(primary_key=True)
    promise_id: Mapped[int] = mapped_column(ForeignKey("promises.id"))
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(40), default="output") # activity/output/outcome/impact
    unit: Mapped[str] = mapped_column(String(80), default="")
    target_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    promise = relationship("Promise", back_populates="indicators")

class Source(Base):
    __tablename__ = "sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(Text, unique=True)
    publisher: Mapped[str] = mapped_column(String(240), default="Unknown")
    source_type: Mapped[str] = mapped_column(String(60), default="news")
    original_source_url: Mapped[str] = mapped_column(Text, default="")
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence = relationship("Evidence", back_populates="source")

class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(primary_key=True)
    promise_id: Mapped[int] = mapped_column(ForeignKey("promises.id"))
    indicator_id: Mapped[int | None] = mapped_column(ForeignKey("indicators.id"), nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    claim: Mapped[str] = mapped_column(Text, default="")
    extracted_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(80), default="")
    publication_date: Mapped[str] = mapped_column(String(20), default="")
    data_date: Mapped[str] = mapped_column(String(20), default="")
    evidence_type: Mapped[str] = mapped_column(String(60), default="reported")
    verification_status: Mapped[str] = mapped_column(String(30), default="pending")
    confidence_note: Mapped[str] = mapped_column(Text, default="")
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    promise = relationship("Promise", back_populates="evidence")
    source = relationship("Source", back_populates="evidence")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    action: Mapped[str] = mapped_column(String(100))
    entity_type: Mapped[str] = mapped_column(String(60))
    entity_id: Mapped[int] = mapped_column(Integer)
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
