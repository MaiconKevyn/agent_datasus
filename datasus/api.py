from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .config import Settings
from .database import Database
from .planner import Planner
from .service import Agent, ExpiredContext


class Question(BaseModel):
    pergunta: str = Field(min_length=1, max_length=2000)
    turno: str | None = Field(default=None, pattern="^[a-f0-9]{32}$")

    @field_validator("pergunta")
    @classmethod
    def nonempty(cls, text):
        if not text.strip():
            raise ValueError("Pergunta vazia.")
        return text.strip()


@asynccontextmanager
async def lifespan(app):
    settings = Settings.load()
    db = Database(settings)
    planner = Planner(settings, db.outcomes_complete)
    app.state.agent = Agent(planner, db)
    try:
        yield
    finally:
        planner.client.close()
        db.close()


app = FastAPI(title="Consulta DATASUS", lifespan=lifespan)


@app.get("/api/status")
def status():
    agent = app.state.agent
    return {"modelo": agent.planner.model, "anos": agent.db.periods}


@app.post("/api/chat")
def chat(q: Question):
    try:
        return app.state.agent.ask(q.pergunta, q.turno)
    except ExpiredContext:
        raise HTTPException(409, "A conversa expirou. Inicie uma nova consulta.")


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="chat")
