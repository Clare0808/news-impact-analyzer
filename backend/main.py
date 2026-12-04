import ssl
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .analysis import analyze_news
from .azure_services import AzureError, AzureServices
from .chat import chat_about_company, crawl_and_analyze
from .models import Analysis, ChatInput, CloudInput, CrawlInput, NewsInput, SpeechInput
from .word_cloud import render_word_cloud


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(Path(__file__).with_name(".env"))
    async with httpx.AsyncClient(
        verify=ssl.create_default_context(), timeout=httpx.Timeout(45, connect=10), follow_redirects=False
    ) as http:
        app.state.azure = AzureServices(http)
        yield


app = FastAPI(title="FinSight Company Research API", lifespan=lifespan)


@app.exception_handler(AzureError)
async def azure_error(_request: Request, error: AzureError) -> JSONResponse:
    return JSONResponse(status_code=error.status, content={"detail": str(error)})


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
    fields = [{"field": str(item["loc"][0]), "message": item["msg"]} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": "請檢查輸入欄位。", "fields": fields})


def azure_services(request: Request) -> AzureServices:
    return request.app.state.azure


Azure = Annotated[AzureServices, Depends(azure_services)]


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(payload: ChatInput, services: Azure):
    return await chat_about_company(services, payload)


@app.post("/api/news/refresh")
async def refresh_news(payload: CrawlInput, services: Azure):
    count = await crawl_and_analyze(services, payload.limit)
    return {"analyzed": count, "limit": payload.limit}


@app.post("/api/analyze", response_model=Analysis)
async def analyze(article: NewsInput, services: Azure):
    return await analyze_news(services, article)


@app.post("/api/word-cloud", response_class=Response, responses={200: {"content": {"image/png": {}}}})
def word_cloud(payload: CloudInput) -> Response:
    try:
        png = render_word_cloud(payload.frequencies)
    except ValueError as error:
        raise HTTPException(status_code=503, detail=str(error)) from None
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/api/speech", response_class=Response, responses={200: {"content": {"audio/mpeg": {}}}})
async def speech(payload: SpeechInput, services: Azure) -> Response:
    audio = await services.speech(payload.text)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
