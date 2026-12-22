import pytest
from jinja2 import Environment


@pytest.mark.parametrize(
    ("option", "expected"),
    [
        ("", "b:2;C:1;"),
        (", case_sensitive=false", "b:2;C:1;"),
        (", case_sensitive=true", "B:1;C:1;b:1;"),
    ],
)
def test_groupby_case_behavior(option, expected):
    template = Environment().from_string(
        "{% for key, values in rows|groupby('location.city', default='C'" + option + ") %}"
        "{{ key }}:{{ values|length }};{% endfor %}"
    )
    rows = [{"location": {"city": "b"}}, {"location": {"city": "B"}}, {}]
    assert template.render(rows=rows) == expected
