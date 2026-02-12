"""SQLAlchemy models for User and Prediction tables."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import bcrypt
import enum

Base = declarative_base()


class UserRole(enum.Enum):
    """User role enumeration."""
    user = "user"
    admin = "admin"


class User(Base):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password = Column(String(255), nullable=False)  # Hashed password
    role = Column(Enum(UserRole), nullable=False, default=UserRole.user)
    
    # Relationship to predictions
    predictions = relationship("Prediction", back_populates="user", cascade="all, delete-orphan")
    
    def set_password(self, password: str):
        """Hash and set the user's password."""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        self.password = hashed.decode('utf-8')
    
    def check_password(self, password: str) -> bool:
        """Verify a password against the hashed password."""
        return bcrypt.checkpw(
            password.encode('utf-8'),
            self.password.encode('utf-8')
        )
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', role='{self.role.value}')>"


class Prediction(Base):
    """Prediction model for storing loan approval predictions."""
    
    __tablename__ = "predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    input_data = Column(JSON, nullable=False)  # JSON field for input features
    prediction = Column(String(50), nullable=False)  # "Approved" or "Rejected"
    probability = Column(Float, nullable=False)  # Prediction probability (0-1)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationship to user
    user = relationship("User", back_populates="predictions")
    
    def __repr__(self):
        return f"<Prediction(id={self.id}, user_id={self.user_id}, prediction='{self.prediction}', probability={self.probability})>"
