import json
from pathlib import Path
import sys


def check(workspace):
    sys.path.insert(0, str(workspace / "lib"))
    from sqlalchemy import Column, Integer, String, create_engine, inspect
    from sqlalchemy.dialects.sqlite import insert
    from sqlalchemy.orm import Session, declarative_base

    base = declarative_base()

    class Item(base):
        __tablename__ = "item"
        id = Column(Integer, primary_key=True)
        label = Column(String, nullable=False)

    engine = create_engine("sqlite://")
    base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            loaded = Item(id=1, label="before")
            unrelated = Item(id=2, label="untouched")
            session.add_all([loaded, unrelated])
            session.flush()
            stmt = insert(Item).values(id=1, label="after")
            stmt = stmt.on_conflict_do_update(
                index_elements=[Item.id], set_={"label": stmt.excluded.label},
            ).returning(Item)
            result = session.scalars(stmt, execution_options={"populate_existing": True}).one()
            if result is not loaded or inspect(loaded).session is not session:
                return ["ORM upsert replaced or detached the existing identity"]
            if session.get(Item, 2) is not unrelated:
                return ["ORM upsert detached an unrelated identity from the same mapper"]
    finally:
        engine.dispose()
    return []


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
