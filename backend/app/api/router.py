from __future__ import annotations
import asyncio, csv, io, json, os, re, secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import StreamingResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_runtime
from app.core.config import settings
from app.core.security import get_current_user, hash_password, verify_password, create_access_token
from app.db.session import get_db
from app.domain_services.data_service import DatasetService
from app.domain_services.report_service import build_analytics_pdf
from app.models import User, Conversation, ChatMessage
from app.repositories.user_repository import UserRepository
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.watchlist_repository import WatchlistRepository
from app.repositories.import_repository import ImportRepository
from app.repositories.settings_repository import SettingsRepository
from app.schemas.auth import RegisterRequest, LoginRequest
from app.schemas.chat import ChatRequest, ConversationCreate, ConversationRename
from app.services.ai_streaming import stream_provider_answer

api = APIRouter()

def ok(data: Any, message: str = "ok"):
    return {"success": True, "message": message, "data": data}

def error(message: str, code: int = 400):
    raise HTTPException(status_code=code, detail=message)

def public_user(user: User):
    return {"id": user.id, "email": user.email, "display_name": user.display_name, "is_admin": user.email.lower() in settings.admin_email_set}

def require_admin(user: User) -> None:
    if user.email.lower() not in settings.admin_email_set:
        error("Dataset imports are restricted to configured administrators. Add your account email to ADMIN_EMAILS in the backend environment.", 403)

@api.get("/health")
def health(request: Request, db: Session = Depends(get_db)):
    runtime = getattr(request.app.state, "runtime", None)
    return ok({"status": "ok" if runtime else "degraded", "dataset_loaded": runtime is not None,
               "records": len(runtime.dataset.frame) if runtime else 0,
               "database": "connected" if db.execute(select(1)).scalar_one() == 1 else "unknown"})

@api.post("/auth/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    users = UserRepository(db)
    if users.get_by_email(email):
        error("An account with this email already exists.", 409)
    user = users.create(email, hash_password(payload.password), payload.display_name)
    return ok({"access_token": create_access_token(user.id), "token_type": "bearer", "user": public_user(user)}, "Account created")

@api.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_email(payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        error("Email or password is incorrect.", 401)
    return ok({"access_token": create_access_token(user.id), "token_type": "bearer", "user": public_user(user)}, "Signed in")

@api.get("/auth/me")
def me(user: User = Depends(get_current_user)):
    return ok(public_user(user))

@api.get("/stats")
def stats(runtime=Depends(get_runtime)):
    return ok(runtime.dataset.stats())

@api.get("/content")
def content(request: Request, page: int = Query(1, ge=1), per_page: int = Query(24, ge=1, le=100), runtime=Depends(get_runtime)):
    params = dict(request.query_params); params.pop("page", None); params.pop("per_page", None)
    ids = params.pop("ids", "").strip()
    if ids:
        try:
            requested_ids = [int(part.strip()) for part in ids.split(",") if part.strip()]
        except ValueError:
            error("ids must be a comma-separated list of integers.")
        if len(requested_ids) > 200: error("A maximum of 200 content IDs can be requested at once.")
        return ok(runtime.dataset.get_records(requested_ids))
    return ok(runtime.dataset.list_content(params, page, per_page))

@api.get("/content/export.csv")
def export_csv(request: Request, runtime=Depends(get_runtime)):
    params = dict(request.query_params)
    frame = runtime.dataset.filter_frame(params)
    columns = ["content_id"] + runtime.dataset.columns
    stream = io.StringIO(); frame[columns].to_csv(stream, index=False)
    return Response(stream.getvalue().encode("utf-8-sig"), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=screenscope_catalog_export.csv"})

@api.get("/content/{content_id}")
def content_detail(content_id: int, runtime=Depends(get_runtime)):
    item = runtime.dataset.get_record(content_id)
    if item is None: error("Content was not found.", 404)
    return ok(item)

@api.get("/search")
def search(q: str = Query(min_length=1, max_length=150), runtime=Depends(get_runtime)):
    results = runtime.dataset.list_content({"q": q}, page=1, per_page=20)
    return ok({"results": results, "suggestions": runtime.dataset.search_suggestions(q, limit=8)})

@api.get("/search/semantic")
def semantic_search(request: Request, q: str = Query(min_length=2, max_length=200), page: int = Query(1, ge=1), per_page: int = Query(24, ge=1, le=100), runtime=Depends(get_runtime)):
    params = dict(request.query_params)
    params.pop("q", None); params.pop("page", None); params.pop("per_page", None)
    result = runtime.recommender.semantic_search(q, params, page, per_page)
    return ok({**result, "query": q, "mode": "tfidf_metadata_relevance"})

@api.get("/suggestions")
def suggestions(q: str = "", runtime=Depends(get_runtime)):
    return ok(runtime.dataset.search_suggestions(q, limit=8) if len(q.strip()) >= 2 else [])

@api.get("/filters")
def filters(runtime=Depends(get_runtime)):
    return ok(runtime.dataset.filter_options())

@api.get("/recommendations/personalized")
def personalized(genres: str = "", types: str = "", limit: int = Query(12, ge=1, le=30), runtime=Depends(get_runtime)):
    genre_list = [x.strip() for x in genres.split(",") if x.strip()]
    type_list = [x.strip() for x in types.split(",") if x.strip()]
    return ok({"items": runtime.recommender.recommend_for_preferences(genre_list, type_list, limit), "preferences": {"genres": genre_list, "types": type_list}})

@api.get("/recommendations/{content_id}")
def recommendations(content_id: int, limit: int = Query(8, ge=1, le=30), runtime=Depends(get_runtime)):
    result = runtime.recommender.recommend(content_id, limit)
    if result is None: error("Content was not found.", 404)
    return ok(result)

@api.get("/analytics/overview")
def analytics(request: Request, runtime=Depends(get_runtime)):
    return ok(runtime.analytics.overview(dict(request.query_params)))

@api.get("/analytics/insights")
def analytics_insights(runtime=Depends(get_runtime)):
    return ok(runtime.analytics.business_insights())

@api.get("/analytics/release-forecast")
def analytics_release_forecast(horizon: int = Query(3, ge=1, le=5), runtime=Depends(get_runtime)):
    return ok(runtime.analytics.release_forecast(horizon))

@api.get("/analytics/genres")
def analytics_genres(runtime=Depends(get_runtime)):
    return ok(runtime.analytics.genres())

@api.get("/analytics/countries")
def analytics_countries(runtime=Depends(get_runtime)):
    return ok(runtime.analytics.countries())

@api.get("/analytics/years")
def analytics_years(runtime=Depends(get_runtime)):
    return ok(runtime.analytics.years())

@api.get("/analytics/report.pdf")
def analytics_pdf(request: Request, runtime=Depends(get_runtime)):
    try:
        payload = runtime.analytics.overview(dict(request.query_params))
        pdf = build_analytics_pdf(payload)
        return Response(pdf.getvalue(), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=screenscope_analytics_report.pdf"})
    except Exception as exc:
        error(f"Could not generate analytics PDF: {exc}", 500)

@api.get("/ai/status")
def ai_status(runtime=Depends(get_runtime)):
    return ok({"available": True, "mode": "provider" if runtime.chat.configured else "catalog", "provider": runtime.chat.provider if runtime.chat.configured else None, "model": runtime.chat.model if runtime.chat.configured else None})

@api.get("/ai/conversations")
def conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = ConversationRepository(db).list_for_user(user.id)
    return ok([{ "id": c.public_id, "title": c.title, "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat() } for c in rows])

@api.post("/ai/conversations", status_code=201)
def create_conversation(payload: ConversationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = ConversationRepository(db).create(user.id, payload.title)
    return ok({"id": conv.public_id, "title": conv.title}, "Conversation created")

@api.get("/ai/conversations/{conversation_id}")
def conversation_detail(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = ConversationRepository(db).get(user.id, conversation_id)
    if not conv: error("Conversation not found.", 404)
    return ok({"id": conv.public_id, "title": conv.title, "messages": [{"id": m.id, "role": m.role, "content": m.content, "metadata": m.metadata_json or {}, "created_at": m.created_at.isoformat()} for m in conv.messages]})

@api.patch("/ai/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, payload: ConversationRename, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = ConversationRepository(db).rename(user.id, conversation_id, payload.title)
    if not conv: error("Conversation not found.", 404)
    return ok({"id": conv.public_id, "title": conv.title})

@api.delete("/ai/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not ConversationRepository(db).delete(user.id, conversation_id): error("Conversation not found.", 404)
    return ok({"deleted": True})

def _conversation(db: Session, user: User, cid: str | None, first_message: str):
    repo = ConversationRepository(db)
    if cid:
        conv = repo.get(user.id, cid)
        if not conv: error("Conversation not found.", 404)
        return conv
    return repo.create_pending(user.id, first_message)

@api.post("/ai/chat")
def ai_chat(payload: ChatRequest, runtime=Depends(get_runtime), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not runtime.chat.check_rate_limit(f"user:{user.id}", limit=30, window_seconds=60):
        error("Too many AI requests. Please wait a minute and try again.", 429)
    conv = _conversation(db, user, payload.conversation_id, payload.message)
    history = [{"role": m.role, "content": m.content} for m in conv.messages[-12:]]
    try:
        result = runtime.chat.answer(payload.message, history)
    except Exception as exc:
        error(f"AI Analyst request failed: {str(exc)[:180]}", 502)
    conversations_repo = ConversationRepository(db)
    conversations_repo.add_message(conv.id, "user", payload.message, commit=False)
    conversations_repo.add_message(conv.id, "assistant", result.get("answer", ""), {"mode": result.get("mode"), "provider": result.get("provider"), "sources": result.get("sources", [])}, commit=False)
    conversations_repo.touch(conv)
    return ok({**result, "conversation_id": conv.public_id})

@api.post("/ai/chat/stream")
async def ai_chat_stream(payload: ChatRequest, runtime=Depends(get_runtime), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not runtime.chat.check_rate_limit(f"user:{user.id}", limit=30, window_seconds=60):
        error("Too many AI requests. Please wait a minute and try again.", 429)
    conv = _conversation(db, user, payload.conversation_id, payload.message)
    history = [{"role": m.role, "content": m.content} for m in conv.messages[-12:]]
    ConversationRepository(db).add_message(conv.id, "user", payload.message)
    conversation_pk = conv.id; conversation_public_id = conv.public_id
    runtime.chat.last_usage = None
    if not runtime.chat.configured:
        result = runtime.chat.answer(payload.message, history)
        db.add(ChatMessage(conversation_id=conversation_pk, role="assistant", content=result.get("answer", ""), metadata_json={"mode": "catalog", "sources": result.get("sources", [])})); db.commit()
        async def fallback_events():
            yield "event: result\ndata: " + json.dumps({"answer": result.get("answer", ""), "mode": "catalog", "sources": result.get("sources", []), "conversation_id": conversation_public_id}) + "\n\n"
        return StreamingResponse(fallback_events(), media_type="text/event-stream", headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})

    async def events():
        chunks=[]
        try:
            async for chunk in stream_provider_answer(runtime.chat, payload.message, history):
                chunks.append(chunk)
                yield "event: delta\ndata: " + json.dumps({"text": chunk}, ensure_ascii=False) + "\n\n"
            answer = "".join(chunks)
            if not answer:
                raise RuntimeError("AI provider returned an empty response")
            from app.db.session import SessionLocal
            with SessionLocal() as session:
                context = runtime.chat._retrieve_context(payload.message)
                session.add(ChatMessage(conversation_id=conversation_pk, role="assistant", content=answer, metadata_json={"mode":"provider", "provider": runtime.chat.provider, "sources": context.get("sources", []), "usage": runtime.chat.last_usage}))
                conversation_row = session.scalar(select(Conversation).where(Conversation.id == conversation_pk))
                if conversation_row:
                    conversation_row.updated_at = datetime.now(timezone.utc)
                session.commit()
            yield "event: done\ndata: " + json.dumps({"mode":"provider", "provider":runtime.chat.provider,"conversation_id":conversation_public_id,"sources": context.get("sources", []),"usage": runtime.chat.last_usage}) + "\n\n"
        except Exception:
            # If a provider stream fails, fall back to a deterministic local catalog answer.
            try:
                context = runtime.chat._retrieve_context(payload.message)
                fallback = runtime.chat._local_answer(payload.message, context)
                from app.db.session import SessionLocal
                with SessionLocal() as session:
                    session.add(ChatMessage(conversation_id=conversation_pk, role="assistant", content=fallback,
                        metadata_json={"mode": "catalog_fallback", "sources": context.get("sources", [])}))
                    session.commit()
                yield "event: result\ndata: " + json.dumps({"answer": fallback, "mode": "catalog_fallback", "sources": context.get("sources", []), "conversation_id": conversation_public_id}, ensure_ascii=False) + "\n\n"
            except Exception:
                yield "event: error\ndata: " + json.dumps({"message": "The AI provider could not complete this response."}) + "\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control":"no-cache", "X-Accel-Buffering":"no"})

@api.get("/watchlist")
def watchlist(user: User = Depends(get_current_user), db: Session = Depends(get_db), runtime=Depends(get_runtime)):
    rows = WatchlistRepository(db).list_for_user(user.id)
    return ok(runtime.dataset.get_records([row.content_id for row in rows]))

@api.post("/watchlist/{content_id}", status_code=201)
def add_watchlist(content_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db), runtime=Depends(get_runtime)):
    if runtime.dataset.get_record(content_id) is None: error("Content was not found.", 404)
    WatchlistRepository(db).add(user.id, content_id)
    return ok({"content_id": content_id}, "Added to My List")

@api.delete("/watchlist/{content_id}")
def remove_watchlist(content_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not WatchlistRepository(db).remove(user.id, content_id): error("Watchlist item not found.", 404)
    return ok({"removed": True})

@api.get("/datasets/preview")
def dataset_preview(limit: int = Query(10, ge=1, le=50), runtime=Depends(get_runtime)):
    frame = runtime.dataset.frame
    visible_columns = runtime.dataset.columns
    sample = [runtime.dataset.to_record(row) for _, row in frame.head(limit).iterrows()]
    missing = {str(column): int(count) for column, count in frame[visible_columns].isna().sum().sort_values(ascending=False).head(20).items() if int(count) > 0}
    return ok({"rows": len(frame), "columns": visible_columns, "preview": sample,
               "missing_values": missing, "exact_duplicates_removed": runtime.dataset.exact_duplicates_removed,
               "source_file": Path(runtime.source_path).name})

@api.post("/datasets/import", status_code=201)
async def import_dataset(file: UploadFile = File(...), runtime=Depends(get_runtime), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    filename = Path(file.filename or "dataset.csv").name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".csv", ".xlsx"}: error("Only CSV and XLSX files are supported.")
    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes: error("File exceeds the 20 MB upload limit.", 413)
    import_dir = Path(settings.upload_dir); import_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename)[:100] or f"dataset{suffix}"
    temp_path = import_dir / f"{secrets.token_hex(8)}_{safe_name}.tmp"
    final_path = import_dir / f"{secrets.token_hex(8)}_{safe_name}"
    rows_seen = 0
    try:
        temp_path.write_bytes(data)
        frame = pd.read_csv(temp_path, low_memory=False) if suffix == ".csv" else pd.read_excel(temp_path)
        rows_seen = len(frame)
        if rows_seen > settings.max_upload_rows: error("Dataset exceeds the maximum row limit.", 413)
        missing = [c for c in ("Title", "Series or Movie") if c not in frame.columns]
        if missing: error("Missing required columns: " + ", ".join(missing))
        blank_titles = int(frame["Title"].isna().sum()); duplicates = int(frame.duplicated().sum())
        candidate = DatasetService(frame, str(final_path))
        if not len(candidate.frame): error("No valid title records found in the uploaded file.")
        from app.domain_services.recommendation_service import RecommendationService
        # Build the recommendation index before activating the new dataset.
        recommender = RecommendationService(candidate)
        temp_path.replace(final_path)
        SettingsRepository(db).set("active_dataset_path", str(final_path))
        report = {"blank_titles": blank_titles, "duplicate_rows": duplicates, "duplicates_removed": candidate.exact_duplicates_removed, "columns": candidate.columns, "missing_values": {str(k): int(v) for k,v in frame.isna().sum().items()}}
        job = ImportRepository(db).create(safe_name, "success", rows_seen, len(candidate.frame), report)
        runtime.dataset = candidate; runtime.recommender = recommender
        from app.domain_services.analytics_service import AnalyticsService
        from app.domain_services.ai_service import ChatService
        runtime.analytics = AnalyticsService(candidate)
        runtime.chat = ChatService(candidate, recommender, runtime.analytics, provider=settings.ai_provider, api_key=settings.ai_api_key, model=settings.ai_model, base_url=settings.ai_base_url, timeout=settings.ai_timeout_seconds)
        runtime.source_path = str(final_path.resolve())
        return ok({"import_id": job.id, "filename": safe_name, "rows_seen": rows_seen, "rows_loaded": len(candidate.frame), "quality": report, "stats": candidate.stats()}, "Dataset validated and activated")
    except HTTPException as exc:
        temp_path.unlink(missing_ok=True)
        ImportRepository(db).create(safe_name, "failed", rows_seen, 0, {"error": str(exc.detail)})
        raise
    except Exception as exc:
        temp_path.unlink(missing_ok=True)
        ImportRepository(db).create(safe_name, "failed", rows_seen, 0, {"error": str(exc)[:300]})
        error("The file could not be validated. Confirm that it is a valid CSV or XLSX file with the required columns.", 400)

@api.get("/datasets/imports")
def import_history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    require_admin(user)
    jobs = ImportRepository(db).recent(50)
    return ok([{ "id": j.id, "filename": j.filename, "status": j.status, "rows_seen": j.rows_seen, "rows_loaded": j.rows_loaded, "report": j.report, "created_at": j.created_at.isoformat()} for j in jobs])
