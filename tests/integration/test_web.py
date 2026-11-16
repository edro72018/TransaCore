import json

from fastapi.testclient import TestClient

from transacore.web.app import create_app


def test_upload_redirects_to_saved_run(tmp_path, config_path):
    app = create_app(config_path, tmp_path / "test.sqlite3")
    contents = json.dumps(
        [
            {
                "source": "alpha",
                "amount": "10.00",
                "currency": "USD",
                "status": "complete",
                "date": "2026-01-02",
            }
        ]
    )

    with TestClient(app) as client:
        response = client.post(
            "/runs",
            files={"file": ("sample.json", contents, "application/json")},
            follow_redirects=False,
        )

    assert response.status_code == 303
    assert response.headers["location"] == "/runs/1"


def test_run_detail_displays_metrics(tmp_path, config_path):
    app = create_app(config_path, tmp_path / "test.sqlite3")
    contents = json.dumps(
        [
            {
                "source": "alpha",
                "amount": "10.10",
                "currency": "USD",
                "status": "complete",
                "date": "2026-01-02",
            },
            {
                "source": "alpha",
                "amount": "0.20",
                "currency": "USD",
                "status": "complete",
                "date": "2026-01-02",
            },
        ]
    )

    with TestClient(app) as client:
        upload = client.post(
            "/runs",
            files={"file": ("sample.json", contents, "application/json")},
            follow_redirects=False,
        )
        response = client.get(upload.headers["location"])

    assert response.status_code == 200
    assert "exitosa" in response.text
    assert "10.30" in response.text


def test_saved_run_is_available_after_recreating_app(tmp_path, config_path):
    database = tmp_path / "test.sqlite3"
    first_app = create_app(config_path, database)
    contents = json.dumps(
        [
            {
                "source": "alpha",
                "amount": "10.00",
                "currency": "USD",
                "status": "complete",
                "date": "2026-01-02",
            }
        ]
    )
    with TestClient(first_app) as client:
        client.post(
            "/runs",
            files={"file": ("sample.json", contents, "application/json")},
            follow_redirects=False,
        )
    second_app = create_app(config_path, database)

    with TestClient(second_app) as client:
        response = client.get("/runs/1")

    assert response.status_code == 200
    assert "sample.json" in response.text
    assert "10.00" in response.text


def test_bad_upload_shows_spanish_error_and_saves_no_run(tmp_path, config_path):
    database = tmp_path / "test.sqlite3"
    app = create_app(config_path, database)

    with TestClient(app) as client:
        response = client.post(
            "/runs",
            files={"file": ("bad.json", "{", "application/json")},
        )

    assert response.status_code == 400
    assert "JSON" in response.text


def test_upload_over_limit_shows_error_without_saving_run(tmp_path, config_path):
    database = tmp_path / "test.sqlite3"
    app = create_app(config_path, database)
    contents = json.dumps([{}] * 1001)

    with TestClient(app) as client:
        response = client.post(
            "/runs",
            files={"file": ("large.json", contents, "application/json")},
        )

    assert response.status_code == 400
    assert "máximo permitido es 1000" in response.text


def test_transactions_filters_and_empty_state(tmp_path, config_path):
    app = create_app(config_path, tmp_path / "test.sqlite3")
    contents = json.dumps(
        [
            {
                "source": "alpha",
                "id": "A1",
                "amount": "10",
                "currency": "USD",
                "status": "complete",
                "date": "2026-03-10",
            },
            {
                "provider": "beta",
                "importe": "5,00",
                "moneda": "EUR",
                "estado": "pendiente",
                "fecha": "11/03/2026",
            },
            {
                "source": "alpha",
                "amount": "not-money",
                "currency": "USD",
                "status": "complete",
                "date": "2026-03-10",
            },
        ]
    )

    with TestClient(app) as client:
        upload = client.post(
            "/runs",
            files={"file": ("sample.json", contents, "application/json")},
            follow_redirects=False,
        )
        run_path = upload.headers["location"]
        filtered = client.get(
            f"{run_path}/transactions",
            params={
                "estado": "exitosa",
                "moneda": "USD",
                "fuente": "alpha",
                "desde": "2026-03-10",
                "hasta": "2026-03-10",
            },
        )
        empty = client.get(
            f"{run_path}/transactions", params={"estado": "cancelada"}
        )

    assert filtered.status_code == 200
    assert "A1" in filtered.text
    assert "B" not in filtered.text
    assert empty.status_code == 200
    assert "No hay transacciones que coincidan" in empty.text


def test_invalid_date_range_and_rejection_details_are_shown_in_spanish(
    tmp_path, config_path
):
    app = create_app(config_path, tmp_path / "test.sqlite3")
    contents = json.dumps(
        [
            {
                "source": "alpha",
                "amount": "not-money",
                "currency": "XYZ",
                "status": "complete",
                "date": "2026-03-10",
            }
        ]
    )

    with TestClient(app) as client:
        upload = client.post(
            "/runs",
            files={"file": ("bad-record.json", contents, "application/json")},
            follow_redirects=False,
        )
        run_path = upload.headers["location"]
        invalid_range = client.get(
            f"{run_path}/transactions",
            params={"desde": "2026-03-11", "hasta": "2026-03-10"},
        )
        rejections = client.get(f"{run_path}/rejections")
        missing = client.get("/runs/999999")

    assert invalid_range.status_code == 400
    assert "La fecha inicial no puede ser posterior" in invalid_range.text
    assert rejections.status_code == 200
    assert "not-money" in rejections.text
    assert "Moneda inválida" in rejections.text
    assert missing.status_code == 404
    assert "No se encontró el procesamiento" in missing.text


def test_interface_uses_local_bootstrap_assets(tmp_path, config_path):
    app = create_app(config_path, tmp_path / "test.sqlite3")

    with TestClient(app) as client:
        page = client.get("/")
        css = client.get("/static/css/bootstrap.min.css")
        script = client.get("/static/js/bootstrap.bundle.min.js")

    assert page.status_code == css.status_code == script.status_code == 200
    assert "cdn." not in page.text
    assert "lang=\"es\"" in page.text
