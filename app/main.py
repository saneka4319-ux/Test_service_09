from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import create_async_engine
from .database import Base, engine, SessionLocal
from .schemas import UserLogin, QuizCreate
from .auth import get_password_hash, verify_password, create_access_token, get_current_user
from .models import User, Quiz
import os

app = FastAPI(
    title="Test_service_09",
    description="Сервис генерации тестов и опросов",
    version="1.0.0"
)

os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/auth/register", summary="Регистрация")
async def register(user: UserLogin):
    async with SessionLocal() as db:
        result = await db.execute(select(User).where(User.username == user.username))
        if result.scalars().first():
            raise HTTPException(status_code=400, detail="Пользователь уже существует")
        hashed = get_password_hash(user.password)
        new_user = User(username=user.username, hashed_password=hashed)
        db.add(new_user)
        await db.commit()
    return {"msg": "Регистрация успешна"}

@app.post("/auth/login", summary="Вход")
async def login(user: UserLogin):
    async with SessionLocal() as db:
        result = await db.execute(select(User).where(User.username == user.username))
        db_user = result.scalars().first()
        if not db_user or not verify_password(user.password, db_user.hashed_password):
            raise HTTPException(status_code=401, detail="Неверное имя или пароль")
        token = create_access_token(db_user.username)
        return {"access_token": token, "token_type": "bearer"}

@app.post("/quizzes/", summary="Создать тест", dependencies=[Depends(get_current_user)])
async def create_quiz(quiz: QuizCreate, current_user=Depends(get_current_user)):
    async with SessionLocal() as db:
        new_quiz = Quiz(title=quiz.title, description=quiz.description, owner_id=current_user.id)
        db.add(new_quiz)
        await db.commit()
        await db.refresh(new_quiz)
        return {
            "id": new_quiz.id,
            "title": new_quiz.title,
            "description": new_quiz.description,
            "owner_id": new_quiz.owner_id
        }

@app.get("/quizzes/", summary="Мои тесты", dependencies=[Depends(get_current_user)])
async def get_my_quizzes(current_user=Depends(get_current_user)):
    async with SessionLocal() as db:
        result = await db.execute(select(Quiz).where(Quiz.owner_id == current_user.id))
        quizzes = result.scalars().all()
        return [
            {"id": q.id, "title": q.title, "description": q.description, "owner_id": q.owner_id}
            for q in quizzes
        ]

@app.get("/", include_in_schema=False)
async def serve_frontend():
    return FileResponse("static/index.html")