from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False)  # Например: "users"
    description = Column(String(255))

    # Связи
    access_rules = relationship("AccessRule", back_populates="resource")

    def __repr__(self):
        return f"<Resource(id={self.id}, code={self.code})>"