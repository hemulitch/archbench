"""Read required JVM tests from fresh Gradle or Surefire JUnit XML reports."""
import xml.etree.ElementTree as ET

from native import TestRunError, results_of


ASSERTION_TYPES = {
    "java.lang.AssertionError",
    "junit.framework.AssertionFailedError",
    "junit.framework.ComparisonFailure",
    "org.junit.ComparisonFailure",
    "org.junit.internal.ArrayComparisonFailure",
    "org.opentest4j.AssertionFailedError",
    "org.opentest4j.MultipleFailuresError",
    "org.assertj.core.error.AssertJMultipleFailuresError",
}


def junit_status(case):
    if case.find("skipped") is not None:
        return "skip"
    if any(case.find(tag) is not None for tag in ("error", "flakyError", "flakyFailure", "rerunFailure", "rerunError")):
        return "error"
    failure = case.find("failure")
    if failure is None:
        return "pass"
    return "failure" if failure.get("type") in ASSERTION_TYPES else "error"


def parse_junit(runner, reports, expected, completed, *, short_names=False):
    records = []
    try:
        for report in reports:
            for case in ET.parse(report).getroot().iter("testcase"):
                class_name, name = case.attrib["classname"], case.attrib["name"]
                selector = class_name.rsplit(".", 1)[-1] if short_names else class_name
                records.append((selector, f"{class_name}::{name}", junit_status(case)))
    except (ET.ParseError, KeyError, OSError) as error:
        raise TestRunError(f"{runner}: invalid report {report}: {error}") from error
    return results_of(runner, expected, records, completed)
