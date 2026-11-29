from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from transacore.config import load_config
from transacore.models import NormalizationConfig, TransactionFilters
from transacore.processing import ProcessingError, process_json
from transacore.storage import Storage
from transacore.validation import FilterValidationError, parse_date_range


_WEB_DIR = Path(__file__).parent


def create_app(
    config_path: str | Path = "config/normalization.json",
    database_path: str | Path = "instance/transacore.sqlite3",
) -> FastAPI:
    config = load_config(config_path)
    storage = Storage(database_path)
    storage.initialize()

    app = FastAPI(title="TransaCore")
    app.state.config = config
    app.state.storage = storage
    app.mount(
        "/static",
        StaticFiles(directory=_WEB_DIR / "static"),
        name="static",
    )
    templates = Jinja2Templates(directory=_WEB_DIR / "templates")

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> HTMLResponse:
        return templates.TemplateResponse(
            request=request,
            name="runs.html",
            context={
                "runs": storage.list_runs(),
                "error": "La solicitud no es válida. Revisa los datos enviados.",
            },
            status_code=422,
        )

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request=request,
            name="runs.html",
            context={"runs": storage.list_runs(), "error": None},
        )

    @app.post("/runs")
    def upload(request: Request, file: UploadFile = File(...)):
        try:
            contents = file.file.read()
            run_id = process_json(
                contents,
                file.filename or "transacciones.json",
                config,
                storage,
            )
        except ProcessingError as exc:
            return templates.TemplateResponse(
                request=request,
                name="runs.html",
                context={"runs": storage.list_runs(), "error": str(exc)},
                status_code=400,
            )
        return RedirectResponse(url=f"/runs/{run_id}", status_code=303)

    @app.get("/runs/{run_id}", response_class=HTMLResponse)
    def run_detail(request: Request, run_id: int) -> HTMLResponse:
        run = storage.get_run(run_id)
        if run is None:
            return HTMLResponse("No se encontró el procesamiento solicitado.", status_code=404)
        return templates.TemplateResponse(
            request=request,
            name="run_detail.html",
            context={"run": run, "metrics": storage.get_metrics(run_id)},
        )

    @app.get("/runs/{run_id}/transactions", response_class=HTMLResponse)
    def transactions(
        request: Request,
        run_id: int,
        estado: str | None = None,
        moneda: str | None = None,
        fuente: str | None = None,
        desde: str | None = None,
        hasta: str | None = None,
    ) -> HTMLResponse:
        run = storage.get_run(run_id)
        if run is None:
            return HTMLResponse(
                "No se encontró el procesamiento solicitado.", status_code=404
            )
        try:
            start_date, end_date = parse_date_range(desde, hasta)
        except FilterValidationError as exc:
            return templates.TemplateResponse(
                request=request,
                name="transactions.html",
                context=_transactions_context(
                    config,
                    run,
                    [],
                    estado=estado,
                    moneda=moneda,
                    fuente=fuente,
                    desde=desde,
                    hasta=hasta,
                    error=str(exc),
                ),
                status_code=400,
            )
        filters = TransactionFilters(
            status=estado or None,
            currency=moneda or None,
            source=fuente or None,
            start_date=start_date,
            end_date=end_date,
        )
        rows = storage.list_transactions(run_id, filters)
        return templates.TemplateResponse(
            request=request,
            name="transactions.html",
            context=_transactions_context(
                config,
                run,
                rows,
                estado=estado,
                moneda=moneda,
                fuente=fuente,
                desde=desde,
                hasta=hasta,
                error=None,
            ),
        )

    @app.get("/runs/{run_id}/rejections", response_class=HTMLResponse)
    def rejections(request: Request, run_id: int) -> HTMLResponse:
        run = storage.get_run(run_id)
        if run is None:
            return HTMLResponse(
                "No se encontró el procesamiento solicitado.", status_code=404
            )
        return templates.TemplateResponse(
            request=request,
            name="rejections.html",
            context={"run": run, "rejections": storage.list_rejections(run_id)},
        )

    return app


def _transactions_context(
    config: NormalizationConfig,
    run: dict,
    rows: list[dict],
    *,
    estado: str | None,
    moneda: str | None,
    fuente: str | None,
    desde: str | None,
    hasta: str | None,
    error: str | None,
) -> dict:
    """Contexto de plantilla compartido por la vista de transacciones."""
    return {
        "run": run,
        "transactions": rows,
        "error": error,
        "filters": {
            "estado": estado,
            "moneda": moneda,
            "fuente": fuente,
            "desde": desde,
            "hasta": hasta,
        },
        "statuses": config.canonical_statuses,
        "currencies": sorted(config.currencies.supported),
        "sources": [source.name for source in config.sources],
    }
