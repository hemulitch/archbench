"""Run focused .NET tests and resolve TRX results against the selected methods/classes."""
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from native import TestRunError, executable, expected_counts, results_of, run_native


def trx_status(element):
    outcome = element.attrib["outcome"]
    if outcome == "Passed":
        return "pass"
    if outcome in {"NotExecuted", "Skipped", "Inconclusive"}:
        return "skip"
    if outcome != "Failed":
        return "error"
    info = element.find("./{*}Output/{*}ErrorInfo")
    error = "" if info is None else "\n".join(info.itertext())
    if any(line.lstrip().startswith(("Assert.", "Assert ")) for line in error.splitlines()):
        return "failure"
    if any(marker in error for marker in ("Xunit.Assert.", "Xunit.Sdk.", "NUnit.Framework.Assert.",
                                          "Microsoft.VisualStudio.TestTools.UnitTesting.Assert.")):
        return "failure"
    return "error"


def parse_trx(report, expected, completed):
    records = []
    try:
        root = ET.parse(report).getroot()
        summary = root.find("./{*}ResultSummary")
        if summary is None or summary.get("outcome") not in {"Completed", "Passed", "Failed"}:
            raise ValueError("missing or unsuccessful TRX run summary")
        methods = {test.attrib["id"]: test.find("./{*}TestMethod").attrib
                   for test in root.findall("./{*}TestDefinitions/{*}UnitTest")}
        for element in root.findall("./{*}Results/{*}UnitTestResult"):
            method = methods[element.attrib["testId"]]
            name = element.attrib["testName"]
            test_class = method["className"].partition(",")[0].rsplit(".", 1)[-1]
            test_method = method["name"].split("(", 1)[0].rsplit(".", 1)[-1]
            selectors = expected.keys() & {test_class, test_method}
            if len(selectors) != 1:
                raise ValueError(f"unexpected or ambiguous test: {test_class}.{test_method}")
            records.append((selectors.pop(), name, trx_status(element)))
    except (ET.ParseError, KeyError, AttributeError, OSError, ValueError) as error:
        raise TestRunError(f".NET: invalid or missing TRX report: {error}") from error
    return results_of(".NET", expected, records, completed)


def run_dotnet_tests(workspace, project, names, flags=()):
    expected = expected_counts(names)
    with tempfile.TemporaryDirectory() as temporary:
        command = [executable("dotnet", workspace), "test", project, "--nologo", "--filter",
                   "|".join(f"FullyQualifiedName~.{name}" for name in names),
                   "--results-directory", temporary, "--logger", "trx;LogFileName=archbench.trx", *flags]
        result = run_native(command, workspace)
        return parse_trx(Path(temporary) / "archbench.trx", expected, result)
