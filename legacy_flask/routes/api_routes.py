"""JSON REST API routes."""
from __future__ import annotations

from io import BytesIO, StringIO

from flask import Blueprint, current_app, jsonify, request, send_file

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _dataset():
    return current_app.extensions.get("dataset_service")


def _error(message: str, status: int = 400):
    return jsonify({"success": False, "message": message, "data": None}), status


def _services_available():
    if _dataset() is None:
        return _error(
            "The catalog is temporarily unavailable. Check the dataset file and application logs.",
            503,
        )
    return None


@api_bp.get("/health")
def health():
    dataset = _dataset()
    state = {
        "status": "ok" if dataset is not None else "degraded",
        "dataset_loaded": dataset is not None,
        "records": len(dataset.frame) if dataset is not None else 0,
    }
    return jsonify({
        "success": dataset is not None,
        "message": "Application health status",
        "data": state,
    }), (200 if dataset is not None else 503)


@api_bp.get("/stats")
def stats():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    return jsonify({"success": True, "data": _dataset().stats()})


@api_bp.get("/content")
def content_list():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    try:
        page = max(1, request.args.get("page", 1, type=int))
        per_page = request.args.get("per_page", 24, type=int)
        per_page = min(100, max(1, per_page))
    except (TypeError, ValueError):
        return _error("Page and per_page must be valid integers.")
    ids = request.args.get("ids", "").strip()
    if ids:
        try:
            requested_ids = [int(part) for part in ids.split(",") if part.strip()]
        except ValueError:
            return _error("ids must be a comma-separated list of integers.")
        if len(requested_ids) > 200:
            return _error("A maximum of 200 content IDs can be requested at once.")
        return jsonify({"success": True, "data": _dataset().get_records(requested_ids)})
    payload = _dataset().list_content(request.args, page=page, per_page=per_page)
    return jsonify({"success": True, "data": payload})


@api_bp.get("/content/<int:content_id>")
def content_detail(content_id: int):
    unavailable = _services_available()
    if unavailable:
        return unavailable
    item = _dataset().get_record(content_id)
    if item is None:
        return _error("Content was not found.", 404)
    return jsonify({"success": True, "data": item})


@api_bp.get("/search")
def search():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    query = request.args.get("q", "").strip()
    if not query:
        return _error("Provide a non-empty q search parameter.")
    results = _dataset().list_content({"q": query}, page=1, per_page=20)
    suggestions = _dataset().search_suggestions(query, limit=8)
    return jsonify({"success": True, "data": {"results": results, "suggestions": suggestions}})


@api_bp.get("/recommendations/<int:content_id>")
def recommendations(content_id: int):
    unavailable = _services_available()
    if unavailable:
        return unavailable
    service = current_app.extensions.get("recommendation_service")
    if service is None:
        return _error("Recommendation engine is unavailable.", 503)
    limit = request.args.get("limit", 8, type=int)
    if limit is None or limit < 1 or limit > 30:
        return _error("limit must be between 1 and 30.")
    results = service.recommend(content_id, limit)
    if results is None:
        return _error("Content was not found.", 404)
    return jsonify({"success": True, "data": results})


@api_bp.get("/recommendations/personalized")
def personalized_recommendations():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    service = current_app.extensions.get("recommendation_service")
    if service is None:
        return _error("Recommendation engine is unavailable.", 503)
    genres = [part.strip() for part in request.args.get("genres", "").split(",") if part.strip()]
    content_types = [part.strip() for part in request.args.get("types", "").split(",") if part.strip()]
    limit = request.args.get("limit", 12, type=int)
    if limit is None or limit < 1 or limit > 30:
        return _error("limit must be between 1 and 30.")
    available_genres = {value.casefold() for value in _dataset().unique_values("Genre")}
    invalid_genres = [value for value in genres if value.casefold() not in available_genres]
    if invalid_genres:
        return _error("One or more selected genres are not in the catalog.")
    available_types = {value.casefold() for value in _dataset().filter_options()["types"]}
    invalid_types = [value for value in content_types if value.casefold() not in available_types]
    if invalid_types:
        return _error("One or more selected content types are not in the catalog.")
    if len(genres) > 20 or len(content_types) > 5:
        return _error("Too many preference values were supplied.")
    results = service.recommend_for_preferences(genres, content_types, limit)
    return jsonify({"success": True, "data": {"items": results, "preferences": {"genres": genres, "types": content_types}}})


@api_bp.get("/suggestions")
def suggestions():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    query = request.args.get("q", "").strip()
    if len(query) < 2:
        return jsonify({"success": True, "data": []})
    return jsonify({"success": True, "data": _dataset().search_suggestions(query, limit=8)})


@api_bp.get("/content/export.csv")
def export_content_csv():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    frame = _dataset().filter_frame(request.args)
    columns = [column for column in _dataset().columns if column in frame.columns]
    export_frame = frame[["content_id"] + columns].copy()
    stream = StringIO()
    export_frame.to_csv(stream, index=False)
    buffer = BytesIO(stream.getvalue().encode("utf-8-sig"))
    buffer.seek(0)
    return send_file(buffer, mimetype="text/csv", as_attachment=True, download_name="netflix_filtered_content.csv")


@api_bp.get("/analytics/report.pdf")
def analytics_pdf_report():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    try:
        from services.report_service import build_analytics_pdf
        payload = current_app.extensions["analytics_service"].overview(request.args.to_dict())
        buffer = build_analytics_pdf(payload)
    except ImportError:
        return _error("PDF reporting requires reportlab. Install the project requirements.", 503)
    except Exception:
        current_app.logger.exception("Analytics PDF generation failed")
        return _error("The analytics report could not be generated.", 500)
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="netflix_analytics_report.pdf",
    )


@api_bp.get("/analytics/overview")
def analytics_overview():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    service = current_app.extensions.get("analytics_service")
    return jsonify({"success": True, "data": service.overview(request.args.to_dict())})


@api_bp.get("/analytics/genres")
def analytics_genres():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    return jsonify({"success": True, "data": current_app.extensions["analytics_service"].genres()})


@api_bp.get("/analytics/countries")
def analytics_countries():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    return jsonify({"success": True, "data": current_app.extensions["analytics_service"].countries()})


@api_bp.get("/analytics/years")
def analytics_years():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    return jsonify({"success": True, "data": current_app.extensions["analytics_service"].years()})


@api_bp.get("/filters")
def filters():
    unavailable = _services_available()
    if unavailable:
        return unavailable
    return jsonify({"success": True, "data": _dataset().filter_options()})


@api_bp.get("/chat/status")
def chat_status():
    service = current_app.extensions.get("chat_service")
    if service is None:
        return jsonify({"success": False, "data": {"available": False, "mode": "unavailable"}}), 503
    return jsonify({"success": True, "data": {
        "available": True,
        "mode": "ai" if service.configured else "catalog",
        "provider": service.provider if service.configured else None,
        "model": service.model if service.configured else None,
        "message": "Live AI is configured." if service.configured else "Catalog chat is ready. Add an AI_API_KEY in .env to enable generated AI answers.",
    }})


@api_bp.post("/chat")
def chat():
    service = current_app.extensions.get("chat_service")
    if service is None:
        return _error("The chat service is unavailable until the catalog is loaded.", 503)
    client_key = request.remote_addr or "unknown"
    if not service.check_rate_limit(client_key):
        return _error("Too many chat requests. Please wait a minute and try again.", 429)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("Send a JSON object with a message field.")
    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return _error("Message must be a non-empty string.")
    history = payload.get("history", [])
    if not isinstance(history, list):
        return _error("History must be a list of chat messages.")
    try:
        result = service.answer(message, history)
    except ValueError as exc:
        return _error(str(exc), 400)
    except Exception:
        current_app.logger.exception("AI chat request failed")
        return _error("The assistant could not process this message. Please try again.", 500)
    return jsonify({"success": True, "data": result})

# Persistent browser-session chat, SSE transport and safe dataset import workflow.
import json as _json
import os as _os
import re as _re
import secrets as _secrets
import tempfile as _tempfile
from pathlib import Path as _Path
from flask import Response, session, stream_with_context


def _store():
    return current_app.extensions['persistence']

def _owner():
    return str(session.get('browser_id') or '')

@api_bp.get('/conversations')
def conversations_list():
    return jsonify({'success': True, 'data': _store().list_conversations(_owner())})

@api_bp.post('/conversations')
def conversations_create():
    payload=request.get_json(silent=True) or {}
    title=str(payload.get('title') or 'New conversation').strip()[:60]
    cid=str(payload.get('id') or _secrets.token_urlsafe(18))
    if not _re.fullmatch(r'[A-Za-z0-9_-]{8,80}',cid): return _error('Invalid conversation id.')
    try:
        _store().save_message(_owner(),cid,title,'user','[Conversation created]',{'system':True})
    except PermissionError: return _error('Conversation not found.',404)
    # Hide the initialization marker from the message history.
    return jsonify({'success':True,'data':{'id':cid,'title':title}}),201

@api_bp.get('/conversations/<conversation_id>')
def conversations_get(conversation_id):
    data=_store().get_conversation(_owner(),conversation_id)
    if data is None: return _error('Conversation not found.',404)
    data['messages']=[m for m in data['messages'] if not m.get('metadata',{}).get('system')]
    return jsonify({'success':True,'data':data})

@api_bp.patch('/conversations/<conversation_id>')
def conversations_rename(conversation_id):
    payload=request.get_json(silent=True) or {}
    title=str(payload.get('title') or '').strip()
    if not title or len(title)>60: return _error('Title must contain 1 to 60 characters.')
    if not _store().rename_conversation(_owner(),conversation_id,title): return _error('Conversation not found.',404)
    return jsonify({'success':True,'data':{'id':conversation_id,'title':title}})

@api_bp.delete('/conversations/<conversation_id>')
def conversations_delete(conversation_id):
    if not _store().delete_conversation(_owner(),conversation_id): return _error('Conversation not found.',404)
    return jsonify({'success':True,'data':{'deleted':True}})

@api_bp.post('/chat/stream')
def chat_stream():
    service=current_app.extensions.get('chat_service')
    if service is None: return _error('Chat service is unavailable.',503)
    if not _store().allow('chat:'+str(request.remote_addr or 'unknown'),limit=30,window=60): return _error('Too many chat requests. Please wait a minute.',429)
    payload=request.get_json(silent=True) or {}
    message=payload.get('message'); cid=str(payload.get('conversation_id') or '')
    if not isinstance(message,str) or not message.strip() or len(message)>service.MAX_MESSAGE_LENGTH: return _error('Message must contain 1 to 2,000 characters.')
    if not _re.fullmatch(r'[A-Za-z0-9_-]{8,80}',cid): return _error('A valid conversation_id is required.')
    history=payload.get('history',[])
    if not isinstance(history,list): return _error('History must be a list.')
    title=str(payload.get('title') or message[:55]).strip()[:60] or 'New conversation'
    try:
        _store().save_message(_owner(),cid,title,'user',message)
        result=service.answer(message,history)
        _store().save_message(_owner(),cid,title,'assistant',result['answer'],{'mode':result.get('mode'),'provider':result.get('provider'),'sources':result.get('sources',[])})
    except ValueError as exc: return _error(str(exc),400)
    except PermissionError: return _error('Conversation not found.',404)
    except Exception:
        current_app.logger.exception('Streaming chat failed'); return _error('The assistant could not process this message.',500)
    def generate():
        # SSE frames are emitted in small chunks. Provider-side token streaming can be
        # enabled later per provider; this transport streams the completed safe response.
        answer=result.get('answer','')
        for start in range(0,len(answer),48):
            yield 'event: delta\ndata: '+_json.dumps({'text':answer[start:start+48]})+'\n\n'
        yield 'event: done\ndata: '+_json.dumps({'mode':result.get('mode'),'provider':result.get('provider'),'sources':result.get('sources',[])})+'\n\n'
    return Response(stream_with_context(generate()),mimetype='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})

@api_bp.post('/data/import')
def import_dataset():
    """Validate and activate a CSV/XLSX upload without overwriting the source dataset."""
    unavailable=_services_available()
    if unavailable: return unavailable
    upload=request.files.get('file')
    if not upload or not upload.filename: return _error('Choose a CSV or XLSX file.')
    filename=_Path(upload.filename).name
    suffix=_Path(filename).suffix.lower()
    if suffix not in {'.csv','.xlsx'}: return _error('Only .csv and .xlsx files are supported.')
    safe_name=_re.sub(r'[^A-Za-z0-9._-]+','_',filename)[:100] or 'dataset'+suffix
    upload_dir=_Path(current_app.config['UPLOAD_FOLDER']); upload_dir.mkdir(parents=True,exist_ok=True)
    temp_path=None
    try:
        with _tempfile.NamedTemporaryFile(prefix='upload_',suffix=suffix,dir=upload_dir,delete=False) as temp:
            temp_path=_Path(temp.name); upload.save(temp)
        import pandas as _pd
        from services.data_service import DatasetService
        frame=_pd.read_csv(temp_path,low_memory=False) if suffix=='.csv' else _pd.read_excel(temp_path)
        rows_seen=len(frame)
        missing=[c for c in ('Title','Series or Movie') if c not in frame.columns]
        if missing: raise ValueError('Missing required columns: '+', '.join(missing))
        blank_titles=int(frame['Title'].isna().sum())
        duplicates=int(frame.duplicated().sum())
        candidate=DatasetService(frame, str(temp_path))
        if len(candidate.frame)==0: raise ValueError('No valid title rows were found.')
        final_path=upload_dir/( _secrets.token_hex(5)+'_'+safe_name)
        _os.replace(temp_path,final_path); temp_path=None
        # Atomically swap the in-memory service references only after validation succeeds.
        old=current_app.extensions['dataset_service']
        candidate.source_path=str(final_path)
        from services.recommendation_service import RecommendationService
        from services.analytics_service import AnalyticsService
        _store().set_meta('active_dataset_path', str(final_path))
        current_app.extensions['dataset_service']=candidate
        current_app.extensions['recommendation_service']=RecommendationService(candidate)
        current_app.extensions['analytics_service']=AnalyticsService(candidate)
        from services.ai_service import ChatService
        cfg=current_app.config
        current_app.extensions['chat_service']=ChatService(candidate,current_app.extensions['recommendation_service'],current_app.extensions['analytics_service'],provider=cfg.get('AI_PROVIDER','openai'),api_key=cfg.get('AI_API_KEY',''),model=cfg.get('AI_MODEL','gpt-4o-mini'),base_url=cfg.get('AI_BASE_URL','https://api.openai.com/v1'),timeout=cfg.get('AI_TIMEOUT_SECONDS',25))
        report={'missing_required_columns':missing,'blank_titles':blank_titles,'duplicate_rows':duplicates,'duplicates_removed':candidate.exact_duplicates_removed,'columns':candidate.columns}
        import_id=_store().log_import(safe_name,'success',rows_seen,len(candidate.frame),report)
        return jsonify({'success':True,'message':'Dataset validated and activated. The original source file was preserved.','data':{'import_id':import_id,'filename':safe_name,'rows_seen':rows_seen,'rows_loaded':len(candidate.frame),'quality':report,'stats':candidate.stats()}}),201
    except Exception as exc:
        if temp_path and temp_path.exists(): temp_path.unlink(missing_ok=True)
        message=str(exc) if isinstance(exc,ValueError) else 'The file could not be processed. Check that it is a valid CSV/XLSX file.'
        import_id=_store().log_import(safe_name,'failed',0,0,{'error':message})
        return jsonify({'success':False,'message':message,'data':{'import_id':import_id}}),400

@api_bp.get('/data/imports')
def import_history():
    return jsonify({'success':True,'data':_store().imports(30)})


@api_bp.get('/csrf')
def csrf_token():
    token=session.get('csrf_token')
    if not token:
        token=_secrets.token_urlsafe(32); session['csrf_token']=token
    return jsonify({'success':True,'data':{'csrf_token':token}})
