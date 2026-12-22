import pytest
from flask import Flask


@pytest.mark.parametrize(
    "values", [[], ["foo", "bar"], [{"name": "first"}, None, 2]],
    ids=["empty", "strings", "mixed"],
)
def test_feature_json_list(values):
    app = Flask(__name__)
    app.testing = True

    @app.get("/values")
    def values_route():
        return values, 201, {"X-Result": "list"}

    response = app.test_client().get("/values")
    assert response.status_code == 201
    assert response.mimetype == "application/json"
    assert response.headers["X-Result"] == "list"
    assert response.get_json() == values
