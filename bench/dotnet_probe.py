"""Run focused dotnet tests and return their TRX outcomes."""
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def run_dotnet_tests(workspace, project, names, flags=()):
    with tempfile.TemporaryDirectory() as temporary:
        result = subprocess.run(
            ["dotnet", "test", project, "--nologo", "--filter",
             "|".join(f"FullyQualifiedName~{name}" for name in names),
             "--results-directory", temporary, "--logger", "trx;LogFileName=archbench.trx", *flags],
            cwd=workspace, capture_output=True, text=True, timeout=540,
        )
        report = Path(temporary) / "archbench.trx"
        detail = "\n".join(part for part in (result.stdout.strip(), result.stderr.strip()) if part)
        if not report.is_file():
            raise RuntimeError(detail)
        tests = {}
        for element in ET.parse(report).getroot().findall(".//{*}UnitTestResult"):
            name = element.attrib["testName"]
            tests[name] = element.attrib["outcome"] == "Passed"
        if not tests or (result.returncode and all(tests.values())):
            raise RuntimeError(detail)
        return tests
