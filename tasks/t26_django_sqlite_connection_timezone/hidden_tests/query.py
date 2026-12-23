import datetime
import json
import sys


def main():
    workspace, alias = sys.argv[1:]
    sys.path.insert(0, workspace)

    import django
    from django.conf import settings
    from django.db import connections, models
    from django.db.models.functions import ExtractHour, TruncHour

    settings.configure(
        USE_TZ=True,
        TIME_ZONE="Africa/Nairobi",
        DATABASES={
            "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:", "TIME_ZONE": "Asia/Bangkok"},
            "utc_archive": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:", "TIME_ZONE": "UTC"},
        },
    )
    django.setup()

    class Event(models.Model):
        happened = models.DateTimeField()

        class Meta:
            app_label = "archbench"

    for database in settings.DATABASES:
        with connections[database].schema_editor() as editor:
            editor.create_model(Event)

    instant = datetime.datetime(2016, 1, 1, 20, 10, tzinfo=datetime.timezone.utc)
    if alias == "utc_archive":
        instant += datetime.timedelta(hours=2)
    events = Event.objects.using(alias)
    events.create(happened=instant)

    expected = instant.astimezone(datetime.timezone(datetime.timedelta(hours=3)))
    values = events.annotate(hour=ExtractHour("happened"), bucket=TruncHour("happened")).values("hour", "bucket").get()
    print(json.dumps({
        "date lookup": events.filter(happened__date=expected.date()).count() == 1,
        "time lookup": events.filter(happened__time=expected.time()).count() == 1,
        "extract hour": values["hour"] == expected.hour,
        "truncate hour": values["bucket"] == expected.replace(minute=0),
    }))


if __name__ == "__main__":
    main()
