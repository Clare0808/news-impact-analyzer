import ssl
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .analysis import analyze_news
from .azure_services import AzureError, AzureServices
from .models import Analysis, CloudInput, NewsInput, SpeechInput
from .news import all_news
from .word_cloud import render_word_cloud


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(Path(__file__).with_name(".env"))
    async with httpx.AsyncClient(
        verify=ssl.create_default_context(), timeout=httpx.Timeout(45, connect=10), follow_redirects=False
    ) as http:
        app.state.azure = AzureServices(http)
        yield


app = FastAPI(title="FinSight News API", lifespan=lifespan)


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


@app.get("/api/news")
def list_news(
    q: Annotated[str, Query(max_length=120)] = "",
    source: Annotated[str, Query(max_length=30)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict:
    query = q.strip().casefold()
    source_filter = source.strip().casefold()
    matches = [
        article for article in all_news().values()
        if (not source_filter or source_filter in (article["source"].casefold(), article["sourceCode"].casefold()))
        and (not query or query in f"{article['title']}\n{article['content']}".casefold())
    ]
    items = [{key: val for key, val in article.items() if key != "content"} for article in matches[offset:offset + limit]]
    return {"items": items, "total": len(matches), "offset": offset, "limit": limit}


@app.get("/api/news/{article_id}")
def get_news(article_id: str) -> dict:
    article = all_news().get(article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="找不到這篇新聞。")
    return article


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
