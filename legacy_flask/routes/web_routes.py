"""HTML page routes."""
from flask import Blueprint, current_app, render_template, request, url_for

web_bp = Blueprint("web", __name__)


def _services():
    return (
        current_app.extensions.get("dataset_service"),
        current_app.extensions.get("recommendation_service"),
        current_app.extensions.get("analytics_service"),
    )


@web_bp.route("/")
def home():
    dataset, recommender, _analytics = _services()
    error = current_app.extensions.get("dataset_error")
    if dataset is None:
        return render_template("index.html", dataset_error=error, stats=None)
    featured = dataset.featured()
    return render_template(
        "index.html",
        dataset_error=None,
        stats=dataset.stats(),
        featured=featured,
        highest_rated=dataset.highest_rated(12),
        top_movies=dataset.highest_rated(6, content_type="Movie"),
        top_series=dataset.highest_rated(6, content_type="Series"),
        latest_added=dataset.latest_added(12),
        featured_recommendations=(
            recommender.recommend(featured["content_id"], 8) if featured and recommender else []
        ),
    )


@web_bp.route("/discover")
def discover():
    dataset, _recommender, _analytics = _services()
    error = current_app.extensions.get("dataset_error")
    if dataset is None:
        return render_template("discover.html", dataset_error=error, results=None, options={})
    page_data = dataset.list_content(
        request.args,
        page=request.args.get("page", 1, type=int) or 1,
        per_page=current_app.config["ITEMS_PER_PAGE"],
    )
    query_params = request.args.to_dict()
    query_params.pop("page", None)
    previous_url = None
    next_url = None
    if page_data["page"] > 1:
        previous_url = url_for(
            "web.discover", **{**query_params, "page": page_data["page"] - 1}
        )
    if page_data["page"] < page_data["pages"]:
        next_url = url_for(
            "web.discover", **{**query_params, "page": page_data["page"] + 1}
        )
    return render_template(
        "discover.html",
        dataset_error=None,
        results=page_data,
        options=dataset.filter_options(),
        filters=request.args,
        previous_url=previous_url,
        next_url=next_url,
    )


@web_bp.route("/content/<int:content_id>")
def content_detail(content_id: int):
    dataset, recommender, _analytics = _services()
    error = current_app.extensions.get("dataset_error")
    if dataset is None:
        return render_template("details.html", dataset_error=error, item=None, recommendations=[])
    item = dataset.get_record(content_id)
    if item is None:
        return render_template("404.html"), 404
    recommendations = recommender.recommend(content_id, 8) if recommender else []
    return render_template(
        "details.html",
        dataset_error=None,
        item=item,
        recommendations=recommendations or [],
    )


@web_bp.route("/my-list")
def my_list():
    dataset, _recommender, _analytics = _services()
    error = current_app.extensions.get("dataset_error")
    return render_template(
        "my_list.html",
        dataset_error=error,
        genre_options=dataset.filter_options()["genres"] if dataset else [],
    )


@web_bp.route("/recommendations")
def recommendations():
    dataset, _recommender, _analytics = _services()
    error = current_app.extensions.get("dataset_error")
    return render_template(
        "recommendations.html",
        dataset_error=error,
        genre_options=dataset.filter_options()["genres"] if dataset else [],
    )


@web_bp.route("/analytics")
def analytics():
    dataset, _recommender, analytics_service = _services()
    error = current_app.extensions.get("dataset_error")
    payload = analytics_service.overview(request.args.to_dict()) if analytics_service else None
    return render_template(
        "analytics.html",
        dataset_error=error,
        analytics=payload,
        options=dataset.filter_options() if dataset else {"genres": [], "countries": [], "types": [], "years": []},
        filters=request.args,
    )


@web_bp.route("/ai-analyst")
def ai_analyst():
    dataset, _recommender, _analytics = _services()
    return render_template(
        "ai_analyst.html",
        dataset_error=current_app.extensions.get("dataset_error"),
        chat_configured=bool(current_app.config.get("AI_API_KEY")),
        catalog_available=dataset is not None,
    )


@web_bp.route('/data-management')
def data_management():
    dataset, _recommender, _analytics = _services()
    return render_template('data_management.html', dataset_error=current_app.extensions.get('dataset_error'), stats=dataset.stats() if dataset else None)
