# app.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dataMod.llm_client import LlamaCppClient
from gameEngine.core import GameEngine

app = FastAPI(title="AI Web Game")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm = LlamaCppClient()
engine = GameEngine(llm)

@app.post("/new-game")
def new_game(theme: str = "fantasy"):
    return engine.new_game(theme)

@app.post("/action")
def action(data: dict):
    return engine.process_action(data["action"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)