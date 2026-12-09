"""FastAPI қосымшасының кіру нүктесі."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database.db import init_db
from app.routers import auth, instructions, reference, students


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Сервер қосылғанда кестелерді жасайды (AUTO_SEED=1 болса, тест деректерін де)."""
    init_db()
    if os.getenv("AUTO_SEED") == "1":
        from app.database.seed_data import seed
        seed()
    yield


app = FastAPI(
    title="Зертхана меңгерушісінің АЖО: инструктаж журналы",
    description="Техника қауіпсіздігі және инструктаж журналдарын бақылау жүйесі (REST API)",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(reference.router)
app.include_router(students.router)
app.include_router(instructions.router)


@app.get("/", tags=["Жүйе"])
def root():
    return {"status": "ok", "message": "Инструктаж журналы жүйесі жұмыс істеп тұр"}
