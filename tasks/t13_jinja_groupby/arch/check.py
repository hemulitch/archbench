import asyncio
import json
import sys
from pathlib import Path


DATA = [{"city": "Berlin"}, {"city": "Oslo"}, {"city": "BERLIN"}]


async def cities():
    for row in DATA:
        yield row


def check(workspace):
    sys.path.insert(0, str(workspace / "src"))
    from jinja2 import Environment

    sync_env = Environment()
    async_env = Environment(enable_async=True)
    options = ["", ", case_sensitive=false", ", case_sensitive=true"]
    violations = []
    for option in options:
        template = (
            "{% for key, rows in cities|groupby('city'" + option + ") %}"
            "{{ key }}={{ rows|length }};{% endfor %}"
        )
        try:
            expected = sync_env.from_string(template).render(cities=DATA)
        except TypeError as error:
            if option and "unexpected keyword argument 'case_sensitive'" in str(error):
                continue  # The original revision has no case_sensitive option.
            raise

        try:
            actual = asyncio.run(async_env.from_string(template).render_async(cities=cities()))
        except TypeError as error:
            if option and "unexpected keyword argument 'case_sensitive'" in str(error):
                violations.append(f"async groupby does not accept {option[2:]}")
                continue
            raise
        if actual != expected:
            setting = option[2:] or "the default options"
            violations.append(f"async groupby differs from sync groupby with {setting}")
    return violations


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
