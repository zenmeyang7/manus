from datetime import datetime
import uuid

from app.domain.models.file import File

from .base import Base
from sqlalchemy import (
    PrimaryKeyConstraint,
    String,
    text,
    Integer,
    DateTime
)

from sqlalchemy.orm import Mapped,mapped_column

class FileModel(Base):
    __tablename__ = "files"
    __table_args__ = (
        PrimaryKeyConstraint("id",name="pk_files_id"),
    )

    id:Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        primary_key=True,
        default=lambda:str(uuid.uuid4())
    )
    filename:Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        server_default=text("''")
    )
    key:Mapped[str] = mapped_column(
            String(255),
            nullable=False,
            server_default=text("''")
    ) #腾讯云cos对象存储的文件路径
    extension:Mapped[str] = mapped_column(
            String(255),
            nullable=False,
            server_default=text("''")
        )
    filepath:Mapped[str] = mapped_column(
            String(255),
            nullable=False,
            server_default=text("''")
        )
    # 领域模型中的字段名为mime_type，数据库历史列名为filetype，这里做列名映射保持一致
    mime_type:Mapped[str] = mapped_column(
            "filetype",
            String(255),
            nullable=False,
            server_default=text("''")
        )
    size:Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default=text("0")
    )
    created_at:Mapped[datetime] = mapped_column(
            DateTime,
            nullable=False,
            server_default=text("CURRENT_TIMESTAMP(0)"),
        )
    updated_at:Mapped[datetime] = mapped_column(
                DateTime,
                nullable=False,
                server_default=text("CURRENT_TIMESTAMP(0)"),
            )

    @classmethod
    def from_domain(cls,file:File)->"FileModel":
        return cls(
            **file.model_dump(mode="json")
        )

    def to_domain(self)->File:
        return File.model_validate(self,from_attributes=True)

    def update_from_domain(self,file:File)->None:

        file_data = file.model_dump(mode="json")

        for field,value in file_data.items():
            setattr(self,field,value)
