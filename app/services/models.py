from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

# from app.db import Base

Base = declarative_base()
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    company=Column(String, nullable=True)
    first_name=Column(String, nullable=True)
    last_name=Column(String, nullable=True)
    pdfs = relationship("PDFDocument", back_populates="owner")

    @property
    def pdfs_available(self) -> bool:
        """Return True if the user has at least one PDF attached."""
        # Accessing self.pdfs will trigger a lazy load if not already loaded.
        return bool(self.pdfs)



class PDFDocument(Base):
    __tablename__ = "pdf_documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    original_filename = Column(String)
    file_path = Column(String, unique=True)
    file_size = Column(Integer)
    upload_date = Column(DateTime, default=datetime.utcnow)
    description = Column(String, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Relationship: Many PDFs belong to one user
    owner = relationship("User", back_populates="pdfs")

