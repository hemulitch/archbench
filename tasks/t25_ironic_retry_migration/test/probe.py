import ast
import json
import logging
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


TEST_ROOT = Path(__file__).resolve().parent
SERVICE_PATH = Path("ironic/common/glance_service/image_service.py")
EXPECTED_IMAGE = {"id": "test-image"}
SCENARIOS = {
    "gets metadata without a failure": (1, 0, EXPECTED_IMAGE, 1),
    "retries one transient Glance failure": (1, 1, EXPECTED_IMAGE, 2),
    "propagates the error with retries disabled": (0, 1, None, 1),
    "propagates the error after exhausting retries": (2, 3, None, 3),
}


class ServiceUnavailable(Exception):
    pass


class GlanceConnectionFailed(Exception):
    def __init__(self, *, endpoint, reason):
        super().__init__(endpoint, reason)


def import_names(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            yield node.module.split(".")[0]


def run_call(workspace, retry_budget, transient_failures):
    source_path = workspace / SERVICE_PATH
    source = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    service = next(node for node in source.body
                   if isinstance(node, ast.ClassDef) and node.name == "GlanceImageService")
    methods = [node for node in service.body if isinstance(node, ast.FunctionDef)
               and node.name in {"__init__", "call"}]
    imports = [node for node in source.body if isinstance(node, (ast.Import, ast.ImportFrom))
               and {"retrying", "tenacity"} & set(import_names(node))]
    scoped_service = ast.ClassDef(
        name=service.name, bases=[], keywords=[], body=methods, decorator_list=[], type_params=[],
    )
    module = ast.fix_missing_locations(ast.Module(body=[*imports, scoped_service], type_ignores=[]))
    logger = logging.Logger("glance-probe")
    logger.addHandler(logging.NullHandler())
    unexpected_error = type("UnexpectedGlanceError", (Exception,), {})
    scope = {
        "CONF": SimpleNamespace(glance=SimpleNamespace(num_retries=retry_budget)),
        "exception": SimpleNamespace(GlanceConnectionFailed=GlanceConnectionFailed),
        "glance_exc": SimpleNamespace(
            ServiceUnavailable=ServiceUnavailable, InvalidEndpoint=unexpected_error,
            CommunicationError=unexpected_error, Forbidden=unexpected_error,
            Unauthorized=unexpected_error, NotFound=unexpected_error, BadRequest=unexpected_error,
        ),
        "LOG": logger,
        "sys": sys,
    }
    exec(compile(module, str(source_path), "exec"), scope)

    attempts = []
    waits = []

    def get(image_id):
        attempts.append(image_id)
        if len(attempts) <= transient_failures:
            raise ServiceUnavailable("Service temporarily unavailable")
        return EXPECTED_IMAGE

    instance = scope[service.name](client=SimpleNamespace(images=SimpleNamespace(get=get)))
    retry = getattr(instance.call, "retry", None)
    if retry is not None:
        retry.sleep = waits.append

    with patch("time.sleep", side_effect=waits.append):
        try:
            result = instance.call("get", EXPECTED_IMAGE["id"])
        except GlanceConnectionFailed:
            result = None
    return result, attempts, waits


def lifecycle_checks(workspace):
    return {
        label: run_call(workspace, budget, failures)
        for label, (budget, failures, _, _) in SCENARIOS.items()
    }


def functional_results(workspace):
    results = {}
    for label, (budget, failures, wanted_result, count) in SCENARIOS.items():
        try:
            result, attempts, _ = run_call(workspace, budget, failures)
        except Exception as error:
            print(f"{label}: {error}", file=sys.stderr)
            results[label] = False
        else:
            results[label] = result == wanted_result and attempts == [EXPECTED_IMAGE["id"]] * count
    return results


def enable_dependencies(mode):
    names = ("target",) if mode == "target" else ("target", "legacy")
    for name in names:
        directory = TEST_ROOT / "deps" / name
        package = "tenacity" if name == "target" else "retrying.py"
        if not (directory / package).exists():
            raise RuntimeError(f"Install the Ironic probe dependencies from {name}.txt into {directory}")
        sys.path.insert(0, str(directory))


def migrated(workspace):
    requirements = {
        re.split(r"[^a-zA-Z0-9_-]", line.strip(), maxsplit=1)[0].lower()
        for line in (workspace / "requirements.txt").read_text(encoding="utf-8").splitlines()
    }
    if "retrying" in requirements or "tenacity" not in requirements:
        return False

    for source in (workspace / "ironic").rglob("*.py"):
        if source.is_relative_to(workspace / "ironic/tests"):
            continue
        try:
            tree = ast.parse(source.read_bytes(), filename=str(source))
        except SyntaxError:
            return False
        if "retrying" in import_names(tree):
            return False
    return all(functional_results(workspace).values())


if __name__ == "__main__":
    workspace, mode = Path(sys.argv[1]), sys.argv[2]
    enable_dependencies(mode)
    if mode == "target":
        result = {"runs the migrated Glance path without retrying": migrated(workspace)}
    else:
        result = functional_results(workspace)
    print(json.dumps(result))
