import os
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://portfolio_admin:portfolio_dev_pass@127.0.0.1:5435/flowengine_db",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=5)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class WorkflowModel(Base):
    __tablename__ = "workflows"

    slug = Column(String(100), primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    graph_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class WorkflowRunModel(Base):
    __tablename__ = "workflow_runs"

    id = Column(String(64), primary_key=True, index=True)
    workflow_slug = Column(String(100), index=True, nullable=False)
    status = Column(String(32), default="COMPLETED")
    duration_ms = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    trace_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
