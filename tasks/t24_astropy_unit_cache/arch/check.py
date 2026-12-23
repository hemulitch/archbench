import json
from pathlib import Path
import pickle
import sys


def check(workspace):
    sys.path.insert(0, str(workspace))
    from astropy import units as u

    unit = u.def_unit("archbench_pickle_unit")
    before = pickle.dumps(unit, protocol=4)
    type_id = unit._get_physical_type_id()
    after = pickle.dumps(unit, protocol=4)

    violations = []
    if before != after:
        violations.append("Serialized unit changes after its physical type ID is computed")
    restored = pickle.loads(after)
    if restored.name != unit.name or restored._get_physical_type_id() != type_id:
        violations.append("Pickle round trip does not preserve the unit definition")
    return violations


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]))))
