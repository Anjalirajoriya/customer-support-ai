import sys
import os
import uuid
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.append(os.path.join(os.path.dirname(__file__), "agents"))
sys.path.append(os.path.join(os.path.dirname(__file__), "database"))

from router import route_query
from database import init_db, save_message, get_recent_history
from auth import register_user, login_user, get_current_user

app = FastAPI(title="Customer Support AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for development only — restrict this to your real frontend URL before deploying
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()  # creates all tables (messages, users, auth_tokens) if they don't exist


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class RegisterRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


@app.get("/")
def root():
    return {"status": "ok"}


@app.post("/register")
def register(request: RegisterRequest):
    user = register_user(request.email, request.password)
    return {"message": "Account created", "user": user}


@app.post("/login")
def login(request: LoginRequest):
    result = login_user(request.email, request.password)
    return {"message": "Login successful", "token": result["token"]}


@app.post("/chat")
def chat(request: ChatRequest, user=Depends(get_current_user)):
    session_id = request.session_id or str(uuid.uuid4())

    history = get_recent_history(session_id, limit=10)
    save_message(session_id, "user", request.message)

    result = route_query(request.message, chat_history=history)

    save_message(session_id, "assistant", result["answer"], agents_used=result["agents_used"])

    return {
        "session_id": session_id,
        "answer": result["answer"],
        "sources": result["sources"],
        "agents_used": result["agents_used"],
    }