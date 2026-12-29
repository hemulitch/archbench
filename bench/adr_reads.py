"""Match successful Read calls to the target files in the agent workspace."""
import os
from pathlib import Path


def record_read(summary, path, native_adrs, target_adrs, workspace=None):
    if not isinstance(path, str) or not path:
        return
    candidate = Path(os.path.normpath(path))
    if workspace is not None and candidate.is_absolute():
        if candidate.is_relative_to(workspace):
            candidate = candidate.relative_to(workspace)
        else:
            # macOS temp directories can be reported via /private/var rather than /var.
            real_workspace = workspace.resolve()
            if not candidate.is_relative_to(real_workspace):
                return
            candidate = candidate.relative_to(real_workspace)
    if '..' in candidate.parts:
        return

    def matches(target):
        return candidate == target or (
            workspace is None and candidate.is_absolute() and candidate.parts[-len(target.parts):] == target.parts
        )

    targets = native_adrs if target_adrs is None else target_adrs
    summary['read_adr'] |= any(matches(adr) for adr in targets) or (
        target_adrs is None and candidate.suffix == '.md' and (
            candidate.parent == Path('docs/adr')
            or (workspace is None and candidate.is_absolute() and candidate.parent.parts[-2:] == ('docs', 'adr'))
        )
    )
    summary['read_diagram'] |= candidate.name == 'architecture.puml'
