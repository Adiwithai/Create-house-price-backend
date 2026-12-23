"""API endpoint tests."""


def test_root_welcome(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert "House Price Prediction API" in body["message"]
    assert body["docs"] == "/docs"


def test_health_model_loaded(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["features"] == [
        "OverallQual", "GrLivArea", "GarageCars", "TotalBsmtSF",
        "FullBath", "TotRmsAbvGrd", "YearBuilt",
    ]
    # Runtime sklearn must match the version the model was trained with.
    assert body["scikit_learn_version"] == body["model_scikit_learn_version"] == "1.6.1"


def test_predict_valid_sample(client, sample):
    res = client.post("/predict", json=sample)
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["currency"] == "USD"
    # Guideline sample: trained model predicts ~$201,466.72
    assert abs(body["predicted_price"] - 201466.72) < 1.0


def test_predict_varies_with_input(client, sample):
    bigger = dict(sample, OverallQual=10, GrLivArea=3500, GarageCars=3,
                  TotalBsmtSF=1800, FullBath=3, TotRmsAbvGrd=12, YearBuilt=2020)
    small = dict(sample, OverallQual=4, GrLivArea=700, GarageCars=0,
                 TotalBsmtSF=0, FullBath=1, TotRmsAbvGrd=4, YearBuilt=1950)
    price_big = client.post("/predict", json=bigger).json()["predicted_price"]
    price_small = client.post("/predict", json=small).json()["predicted_price"]
    assert price_big > price_small > 0


def test_predict_missing_field(client, sample):
    del sample["GrLivArea"]
    res = client.post("/predict", json=sample)
    assert res.status_code == 422
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "validation_error"
    assert any(d["field"] == "GrLivArea" for d in body["error"]["details"])


def test_predict_invalid_type(client, sample):
    sample["OverallQual"] = "very good"
    res = client.post("/predict", json=sample)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "validation_error"


def test_predict_out_of_range(client, sample):
    sample["OverallQual"] = 99
    res = client.post("/predict", json=sample)
    assert res.status_code == 422
    assert any(d["field"] == "OverallQual" for d in res.json()["error"]["details"])


def test_predict_negative_area(client, sample):
    sample["GrLivArea"] = -500
    assert client.post("/predict", json=sample).status_code == 422


def test_predict_extra_field_rejected(client, sample):
    sample["Neighborhood"] = "NoRidge"
    assert client.post("/predict", json=sample).status_code == 422


def test_predict_empty_body(client):
    assert client.post("/predict", json={}).status_code == 422


def test_docs_and_openapi(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/predict" in spec["paths"] and "/health" in spec["paths"]


def test_not_found_error_shape(client):
    res = client.get("/no-such-endpoint")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["error"]["code"] == "not_found"


def test_cors_preflight_from_frontend(client, sample):
    res = client.options(
        "/predict",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://localhost:5173"
