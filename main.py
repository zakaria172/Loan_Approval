from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from passlib.context import CryptContext
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from typing import List
import os
import joblib
import numpy as np
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from backend.db import init_db, get_db
from backend.models import User, Prediction

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "CHANGE_ME_LONG_SECRET_32CHARS_MIN")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@mail.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin#2026!Kp9xQ2")

import bcrypt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8')[:72], salt)
    return hashed.decode('utf-8')

# Mock pwd_context for compatibility with existing code if any
class PwdContext:
    def verify(self, p, h): return verify_password(p, h)
    def hash(self, p): return get_password_hash(p)

pwd_context = PwdContext()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

from fastapi.middleware.cors import CORSMiddleware

from contextlib import asynccontextmanager

def create_admin_user():
    db = next(get_db())
    try:
        # Check if admin exists
        admin = db.query(User).filter(User.email == ADMIN_EMAIL).first()
        hashed_password = pwd_context.hash(ADMIN_PASSWORD)
        
        if not admin:
            new_admin = User(
                email=ADMIN_EMAIL,
                password=hashed_password,
                role="admin"
            )
            db.add(new_admin)
            print(f"Admin user created: {ADMIN_EMAIL}")
        else:
            # Update password and role to match .env
            admin.password = hashed_password
            admin.role = "admin"
            print(f"Admin user updated: {ADMIN_EMAIL}")
        
        db.commit()
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    init_db()
    # Create default admin user
    create_admin_user()
    yield

app = FastAPI(title="Système de Crédit", lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=static_dir)

# Chargement du moteur d'analyse et métadonnées
model = None
model_info = {"name": "Algorithme de Classification", "accuracy": 0.8536, "trained_at": datetime.now()}
model_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "model.pkl")
try:
    if os.path.exists(model_path):
        model = joblib.load(model_path)
        # Tentative de chargement des paramètres système
        metadata_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "model_metadata.pkl")
        if os.path.exists(metadata_path):
            model_info = joblib.load(metadata_path)
    else:
        print(f"Warning: model.pkl not found at {model_path}")
except Exception as e:
    print(f"Warning: Could not load model: {e}")


# --- Encoding Mappings ---
ENCODING_MAPS = {
    "Gender": {"Female": 0, "Male": 1},
    "Married": {"No": 0, "Yes": 1},
    "Dependents": {"0": 0, "1": 1, "2": 2, "3+": 3},
    "Education": {"Graduate": 0, "Not Graduate": 1},
    "Self_Employed": {"No": 0, "Yes": 1},
    "Property_Area": {"Rural": 0, "Semiurban": 1, "Urban": 2}
}


# --- Pydantic Models ---
class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None
    user_id: Optional[int] = None


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    role: str

    class Config:
        from_attributes = True


class PredictionInput(BaseModel):
    features: dict


class PredictionResponse(BaseModel):
    id: int
    prediction: str
    probability: float
    created_at: datetime

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    predictions: List[PredictionResponse]


class MetricsResponse(BaseModel):
    name: str
    accuracy: float
    trained_at: Optional[datetime] = None


class MessageResponse(BaseModel):
    message: str


# --- Helper Functions ---
# Helper functions removed (defined above)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()




# --- Authentication Dependencies ---
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = get_user_by_email(db, email)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    return current_user


async def require_admin(current_user: User = Depends(get_current_active_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


# --- Public Endpoints ---


@app.get("/")
async def home(request: Request):
    """Serve home page"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    existing = get_user_by_email(db, user_data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    hashed_password = get_password_hash(user_data.password)
    new_user = User(email=user_data.email, password=hashed_password, role="user")
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login and get access token"""
    user = get_user_by_email(db, form_data.username)
    if not user or not verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role, "user_id": user.id},
        expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


# --- Protected User Endpoints ---
@app.post("/api/predict", response_model=PredictionResponse)
def predict(
    input_data: PredictionInput,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Évaluer une demande de prêt"""
    if model is None:
        raise HTTPException(status_code=500, detail="Analyseur non disponible")

    try:
        # Encode categorical features
        gender_enc = ENCODING_MAPS["Gender"].get(input_data.features.get("Gender"), 1)
        married_enc = ENCODING_MAPS["Married"].get(input_data.features.get("Married"), 0)
        dependents_enc = ENCODING_MAPS["Dependents"].get(str(input_data.features.get("Dependents")), 0)
        education_enc = ENCODING_MAPS["Education"].get(input_data.features.get("Education"), 0)
        self_employed_enc = ENCODING_MAPS["Self_Employed"].get(input_data.features.get("Self_Employed"), 0)
        property_area_enc = ENCODING_MAPS["Property_Area"].get(input_data.features.get("Property_Area"), 0)

        # Extract features in correct order
        features = [
            gender_enc,
            married_enc,
            dependents_enc,
            education_enc,
            self_employed_enc,
            float(input_data.features.get("ApplicantIncome", 0)),
            float(input_data.features.get("CoapplicantIncome", 0)),
            float(input_data.features.get("LoanAmount", 0)),
            float(input_data.features.get("Loan_Amount_Term", 360)),
            float(input_data.features.get("Credit_History", 1)),
            property_area_enc,
        ]
        features_array = np.array([features])

        prediction = model.predict(features_array)[0]
        proba = model.predict_proba(features_array)[0]
        probability = float(max(proba))

        # Save prediction
        db_prediction = Prediction(
            userid=current_user.id,
            inputdata=input_data.features,
            prediction="Approved" if prediction == 1 else "Rejected",
            probability=probability
        )
        db.add(db_prediction)
        db.commit()
        db.refresh(db_prediction)

        return db_prediction
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Prediction error: {str(e)}")


@app.get("/api/history", response_model=HistoryResponse)
def get_history(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's last 10 predictions"""
    predictions = (
        db.query(Prediction)
        .filter(Prediction.userid == current_user.id)
        .order_by(Prediction.created_at.desc())
        .limit(10)
        .all()
    )
    return {"predictions": predictions}


@app.get("/api/metrics", response_model=MetricsResponse)
def get_metrics(current_user: User = Depends(get_current_active_user)):
    """Get model metrics"""
    return model_info


# --- Protected Admin Endpoints ---
@app.get("/api/admin/users", response_model=list[UserResponse])
def list_users(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """List all users (admin only)"""
    return db.query(User).all()


@app.delete("/api/admin/users/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete a user (admin only)"""
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db.delete(user)
    db.commit()
    return {"message": f"User {user_id} deleted successfully"}


@app.get("/api/admin/users/{user_id}/history", response_model=HistoryResponse)
def get_user_history(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get any user's prediction history (admin only)"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    predictions = (
        db.query(Prediction)
        .filter(Prediction.userid == user_id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    return {"predictions": predictions}


# --- Static HTML Pages Routes ---
@app.get("/register")
async def register_page(request: Request):
    """Serve registration page"""
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/login")
async def login_page(request: Request):
    """Serve login page"""
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/predict")
async def predict_page(request: Request):
    """Serve prediction page (authentication handled by frontend)"""
    return templates.TemplateResponse("predict.html", {"request": request})


@app.get("/history")
async def history_page(request: Request):
    """Serve history page (authentication handled by frontend)"""
    return templates.TemplateResponse("history.html", {"request": request})


@app.get("/metrics")
async def metrics_page(request: Request):
    """Serve metrics page (authentication handled by frontend)"""
    return templates.TemplateResponse("metrics.html", {"request": request})


@app.get("/admin")
async def admin_page(request: Request):
    """Serve admin page (authentication handled by frontend)"""
    return templates.TemplateResponse("admin.html", {"request": request})
