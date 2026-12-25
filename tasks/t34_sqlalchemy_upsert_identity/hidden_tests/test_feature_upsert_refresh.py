import pytest
from sqlalchemy import create_engine
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str]


@pytest.mark.parametrize("source", ["statement", "session"])
def test_feature_returning_refreshes_loaded_rows(source):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            loaded = Item(id=1, label="before")
            session.add(loaded)
            session.flush()
            stmt = insert(Item).values([
                {"id": 1, "label": "updated"},
                {"id": 2, "label": "inserted"},
            ])
            stmt = stmt.on_conflict_do_update(
                index_elements=[Item.id], set_={"label": stmt.excluded.label},
            ).returning(Item)
            options = {"populate_existing": True}
            if source == "statement":
                stmt = stmt.execution_options(**options)
                options = {}
            rows = session.scalars(stmt, execution_options=options).all()
            assert {item.id: item.label for item in rows} == {1: "updated", 2: "inserted"}
    finally:
        engine.dispose()
