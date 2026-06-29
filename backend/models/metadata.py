from sqlalchemy import Column, Integer, String, DateTime, Date
from db.database import Base


class Metadata(Base):
    __tablename__ = "metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    table_name = Column(String(100), unique=True, nullable=False, index=True)
    project_no = Column(String(100), default="")
    genome_name = Column(String(200), default="")
    upload_date = Column(Date, nullable=True)
    row_count = Column(Integer, default=0)
    created_at = Column(DateTime, server_default="NOW()")