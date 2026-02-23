# api/main.py — FastAPI бэкенд для React-фронта (деплой на Vercel — только фронт; бэкенд — Railway/Render)
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Импорты core — запуск из корня проекта (uvicorn api.main:app)
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.kie_ai_client import check_video_status, generate_video
from core.pipeline import run_search
from core.script_generator import generate_script, update_prompt_and_subtitles_from_edits
from core.synthesizer import extract_formats_from_synthesis, generate_synthesis
from core.zapcap_client import add_subtitles, check_subtitles_status


class SynthesisRequest(BaseModel):
    keywords: str = ""


class SynthesisResponse(BaseModel):
    synthesis: str


class FormatsRequest(BaseModel):
    synthesis: str


class FormatsResponse(BaseModel):
    formats: list[str]


class Brief(BaseModel):
    topic: str
    format: str
    tone: str
    key_message: str = ""
    target_audience: str = ""
    additional_context: str = ""


class ScriptRequest(BaseModel):
    synthesis: str
    brief: Brief


class ScriptResponse(BaseModel):
    scenario: str
    sora_prompt: str
    voiceover: str
    subtitles: str


class ScriptUpdateRequest(BaseModel):
    scenario: str
    voiceover: str


class ScriptUpdateResponse(BaseModel):
    sora_prompt: str
    subtitles: str


class GenerationStartRequest(BaseModel):
    sora_prompt: str


class GenerationStartResponse(BaseModel):
    video_id: str
    status: str


class GenerationStatusResponse(BaseModel):
    status: str
    video_url: str | None = None
    error: str | None = None


class SubtitlesStartRequest(BaseModel):
    video_url: str
    subtitles_text: str


class SubtitlesStartResponse(BaseModel):
    video_id: str
    task_id: str
    status: str


class SubtitlesStatusResponse(BaseModel):
    status: str
    result_url: str | None = None
    error: str | None = None


@asynccontextmanager
def lifespan(app: FastAPI):
    yield


app = FastAPI(title="Viral Video API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str
    top_n: int | None = None
    clear_first: bool = False


class SearchResponse(BaseModel):
    success: bool
    message: str
    rows_count: int | None = None


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/search", response_model=SearchResponse)
def post_search(req: SearchRequest):
    """Запускает поиск Shorts, скачивание, анализ и запись в таблицу. Может выполняться несколько минут."""
    result = run_search(req.query, top_n=req.top_n, clear_first=req.clear_first)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return SearchResponse(
        success=result["success"],
        message=result["message"],
        rows_count=result.get("rows_count"),
    )


@app.post("/api/synthesis", response_model=SynthesisResponse)
def post_synthesis(req: SynthesisRequest):
    synthesis = generate_synthesis(ключевые_слова=req.keywords or "товарная тематика")
    if not synthesis:
        raise HTTPException(status_code=502, detail="Не удалось сгенерировать сводку")
    return SynthesisResponse(synthesis=synthesis)


@app.post("/api/formats", response_model=FormatsResponse)
def post_formats(req: FormatsRequest):
    formats = extract_formats_from_synthesis(req.synthesis or "")
    return FormatsResponse(formats=formats)


@app.post("/api/script", response_model=ScriptResponse)
def post_script(req: ScriptRequest):
    brief = {
        "topic": req.brief.topic,
        "format": req.brief.format,
        "tone": req.brief.tone,
        "key_message": req.brief.key_message,
        "target_audience": req.brief.target_audience,
        "additional_context": req.brief.additional_context,
    }
    script = generate_script(req.synthesis, brief)
    if not script.get("scenario") and not script.get("sora_prompt"):
        raise HTTPException(status_code=502, detail="Не удалось сгенерировать сценарий")
    return ScriptResponse(
        scenario=script.get("scenario", ""),
        sora_prompt=script.get("sora_prompt", ""),
        voiceover=script.get("voiceover", ""),
        subtitles=script.get("subtitles", ""),
    )


@app.post("/api/script/update", response_model=ScriptUpdateResponse)
def post_script_update(req: ScriptUpdateRequest):
    out = update_prompt_and_subtitles_from_edits(req.scenario, req.voiceover)
    return ScriptUpdateResponse(
        sora_prompt=out.get("sora_prompt", ""),
        subtitles=out.get("subtitles", ""),
    )


@app.post("/api/generation/start", response_model=GenerationStartResponse)
def post_generation_start(req: GenerationStartRequest):
    result = generate_video(sora_prompt=req.sora_prompt)
    if result.get("status") == "failed":
        raise HTTPException(status_code=502, detail=result.get("error", "Ошибка Kie AI"))
    return GenerationStartResponse(
        video_id=result.get("video_id", ""),
        status=result.get("status", "processing"),
    )


@app.get("/api/generation/status", response_model=GenerationStatusResponse)
def get_generation_status(task_id: str):
    result = check_video_status(task_id)
    return GenerationStatusResponse(
        status=result.get("status", "failed"),
        video_url=result.get("video_url") or None,
        error=result.get("error"),
    )


@app.post("/api/subtitles/start", response_model=SubtitlesStartResponse)
def post_subtitles_start(req: SubtitlesStartRequest):
    result = add_subtitles(video_url=req.video_url, subtitles_text=req.subtitles_text)
    if result.get("status") == "failed":
        raise HTTPException(status_code=502, detail=result.get("error", "Ошибка Zapcap"))
    return SubtitlesStartResponse(
        video_id=result.get("video_id", ""),
        task_id=result.get("task_id", ""),
        status=result.get("status", "processing"),
    )


@app.get("/api/subtitles/status", response_model=SubtitlesStatusResponse)
def get_subtitles_status(video_id: str, task_id: str):
    result = check_subtitles_status(video_id=video_id, task_id=task_id)
    return SubtitlesStatusResponse(
        status=result.get("status", "failed"),
        result_url=result.get("result_url") or None,
        error=result.get("error"),
    )
