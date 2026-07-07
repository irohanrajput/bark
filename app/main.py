from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import settings
from app.logging import configure_logging, log
from app.stt.router import router as stt_router
from app.telemetry import timed

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("startup", app=settings.app_name, env=settings.env)
    yield
    log.info("shutdown")


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(stt_router)


class EchoIn(BaseModel):
    text: str


class EchoOut(BaseModel):
    reply: str


@timed("build_reply")
async def build_reply(text: str) -> str:
    return f"you said: {text}"


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/echo", response_model=EchoOut)
async def echo(body: EchoIn) -> EchoOut:
    log.info("echo_request", text=body.text)
    return EchoOut(reply=await build_reply(body.text))


@app.websocket("/ws")
async def ws(websocket: WebSocket) -> None:
    await websocket.accept()
    log.info("ws_connected")
    try:
        while True:
            msg = await websocket.receive_text()
            await websocket.send_text(f"echo: {msg}")
    except WebSocketDisconnect:
        log.info("ws_disconnected")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")
