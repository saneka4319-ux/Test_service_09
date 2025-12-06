from pydantic import BaseModel

class UserLogin(BaseModel):
    username: str
    password: str

class QuizCreate(BaseModel):
    title: str
    description: str = ""