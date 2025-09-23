from sqlalchemy import String, Integer, ForeignKey, Text, JSON, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from app.db.base import Base
import enum
from uuid import uuid4

def now(): return datetime.now(timezone.utc)

class SessionStatus(str, enum.Enum):
    QUEUED="QUEUED"; PROVISIONING="PROVISIONING"; RUNNING="RUNNING"
    PASSED="PASSED"; FAILED="FAILED"; CANCELLED="CANCELLED"; TIMEOUT="TIMEOUT"

class ExecEnvState(str, enum.Enum):
    NEW="NEW"; SPINNING_UP="SPINNING_UP"; READY="READY"; RUNNING_TEST="RUNNING_TEST"
    TERMINATED="TERMINATED"; FAILED="FAILED"

class Tenant(Base):
    __tablename__ = "tenant"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class TestSuite(Base):
    __tablename__ = "test_suite"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenant.id"))
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Test(Base):
    __tablename__ = "test"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    suite_id: Mapped[str] = mapped_column(ForeignKey("test_suite.id"))
    name: Mapped[str] = mapped_column(String)
    type: Mapped[str] = mapped_column(String)  # 'web' | 'mobile'
    config: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    steps: Mapped[list["Step"]] = relationship(back_populates="test", cascade="all, delete")

class Step(Base):
    __tablename__ = "step"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    test_id: Mapped[str] = mapped_column(ForeignKey("test.id"))
    ordinal: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String)  # action|assert|wait...
    spec_yaml: Mapped[str | None] = mapped_column(Text)
    spec_json: Mapped[dict | None] = mapped_column(JSON)
    test: Mapped["Test"] = relationship(back_populates="steps")
    step_results: Mapped[list["StepResult"]] = relationship(back_populates="step", cascade="all, delete-orphan")

class ExecEnv(Base):
    __tablename__ = "exec_env"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    address: Mapped[str | None] = mapped_column(String)
    vnc_port: Mapped[int | None] = mapped_column(Integer)
    mcp_bridge_port: Mapped[int | None] = mapped_column(Integer)
    device: Mapped[str | None] = mapped_column(String)
    browser: Mapped[str | None] = mapped_column(String)
    heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    state: Mapped[ExecEnvState] = mapped_column(Enum(ExecEnvState), default=ExecEnvState.NEW)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Session(Base):
    __tablename__ = "session"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    test_id: Mapped[str] = mapped_column(ForeignKey("test.id"))
    exec_env_id: Mapped[str | None] = mapped_column(ForeignKey("exec_env.id"))
    trigger: Mapped[str | None] = mapped_column(String)
    status: Mapped[SessionStatus] = mapped_column(Enum(SessionStatus), default=SessionStatus.QUEUED)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    stats: Mapped[dict] = mapped_column(JSON, default=dict)
    artifacts: Mapped[dict] = mapped_column(JSON, default=dict)

class StepResult(Base):
    __tablename__ = "step_result"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey("session.id"))
    step_id: Mapped[str] = mapped_column(ForeignKey("step.id"))
    ordinal: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String) # PASSED|FAILED|SKIPPED
    logs_address: Mapped[str | None] = mapped_column(Text)
    screenshot_address: Mapped[str | None] = mapped_column(Text)
    video_address: Mapped[str | None] = mapped_column(Text)
    step_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    step: Mapped["Step"] = relationship(back_populates="step_results")