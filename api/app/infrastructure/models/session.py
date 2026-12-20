from datetime import datetime
from typing import Any, Dict, List
import uuid

from .base import Base
from sqlalchemy import (
    PrimaryKeyConstraint,
    String,
    text,
    Integer,
    Text,
    DateTime
)
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.domain.models.session import Session

class SessionModel(Base):
    __tablename__ = "sessions"
    __table_args__ = (
        PrimaryKeyConstraint("id",name="pk_session_id"),
    )
    id:Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        primary_key=True,
        default=lambda:str(uuid.uuid4())
    )
    sandbox_id:Mapped[str] =mapped_column(String(255),nullable=True)
    task_id:Mapped[str] = mapped_column(String(255),nullable=True)
    title:Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        server_default=text("''::character varying"),
    )
    unread_message_count:Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0")
    )
    latest_message:Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("''::text"),
    )
    latest_message_at :Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )
    events:Mapped[List[Dict[str,Any]]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )
    files:Mapped[List[Dict[str,Any]]] = mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'[]'::jsonb"),
    )
    memories:Mapped[Dict[str,Any]] =mapped_column(
        JSONB,
        nullable=False,
        server_default=text("'{}'::jsonb")
    )
    status:Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        server_default="''::character varying"
    )
    updated_at:Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        onupdate=datetime.now,
        server_default=text("CURRENT_TIMESTAMP(0)"),
    )
    created_at:Mapped[datetime] = mapped_column(
            DateTime,
            nullable=False,
            onupdate=datetime.now,
            server_default=text("CURRENT_TIMESTAMP(0)"),
    )

    @classmethod
    def from_domain(cls,session:Session)->"SessionModel":
        return cls(
            **session.model_dump(
                mode="python",
                exclude={"memories","files","events","updated_at","created_at"}
            ),
        **session.model_dump(
            mode="json",
            include={"memories","files","events"},
        )
        )

    def to_domain(self)->Session:
        return Session.model_validate(self,from_attributes=True)

    def update_from_domain(self,session:Session)->None:
        base_data = session.model_dump(mode="python",
                                       exclude={"memories","files","events","updated_at","created_at"}
                                       )
        json_data = session.model_dump(
            mode="json",
            include={"memories","files","events"}
        )
        for field,value in {**base_data,**json_data}.items():
            setattr(self,field,value)
