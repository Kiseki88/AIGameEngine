from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from engine import LLMEngine
import asyncio

app = FastAPI(title="DeathDrawNear - AirLLM Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = LLMEngine()

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: list[Message]
    max_tokens: int = 120

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        # Convert to list-of-dicts for apply_chat_template
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        
        response = await asyncio.to_thread(
            engine.generate,
            messages,
            max_new_tokens=request.max_tokens,
        )
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Optional: streaming endpoint (SSE)
@app.get("/chat-stream")
async def chat_stream(prompt: str, max_tokens: int = 120):
    # For simplicity, non-chat-template version
    streamer = engine.generate_stream(prompt, max_new_tokens=max_tokens)
    
    async def event_generator():
        try:
            for token in streamer:
                yield f"data: {token}\n\n"
                await asyncio.sleep(0.01)
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"
    
    return event_generator()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)