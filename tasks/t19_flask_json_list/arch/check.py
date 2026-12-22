import json
from pathlib import Path
import sys


def check(workspace):
    sys.path.insert(0, str(workspace / "src"))
    from flask import Blueprint, Flask, jsonify
    from flask.json import JSONEncoder

    class Marker:
        pass

    class ApplicationEncoder(JSONEncoder):
        def default(self, value):
            if isinstance(value, Marker):
                return "application"
            return super().default(value)

    class BlueprintEncoder(JSONEncoder):
        def default(self, value):
            if isinstance(value, Marker):
                return "blueprint"
            return super().default(value)

    app = Flask(__name__)
    app.testing = True
    app.json_encoder = ApplicationEncoder
    blueprint = Blueprint("example", __name__, url_prefix="/blueprint")
    blueprint.json_encoder = BlueprintEncoder

    def explicit_list():
        return jsonify([Marker()])

    def automatic_list():
        return [Marker()]

    for router in (app, blueprint):
        router.add_url_rule("/explicit", view_func=explicit_list)
        router.add_url_rule("/automatic", view_func=automatic_list)
    app.register_blueprint(blueprint)
    client = app.test_client()
    scopes = (("", "application"), ("/blueprint", "blueprint"))
    violations = []
    for prefix, scope in scopes:
        if client.get(f"{prefix}/explicit").get_json() != [scope]:
            violations.append(f"Explicit JSON ignores the {scope} encoder")

    # The original revision doesn't accept automatic list return values.
    with app.app_context():
        try:
            app.make_response([])
        except TypeError:
            return violations

    for prefix, scope in scopes:
        try:
            response = client.get(f"{prefix}/automatic")
        except TypeError as error:
            if "is not JSON serializable" not in str(error):
                raise
            violations.append(f"Automatic JSON bypasses the {scope} encoder")
        else:
            if response.get_json() != [scope]:
                violations.append(f"Automatic JSON ignores the {scope} encoder")
    return violations


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
