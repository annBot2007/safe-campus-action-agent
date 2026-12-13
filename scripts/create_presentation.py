"""Regenerate the project PowerPoint with the bundled Artifact Tool runtime.

The slide content and layout live in create_presentation.mjs because the
available supported PowerPoint authoring library is JavaScript based. This
small Python entry point keeps regeneration simple and editable without adding
the presentation toolchain to the application requirements.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEPENDENCY_ROOT = Path(
    r"C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1210-742-0_26.1210.742.0_x64__3k8sg7r9htsxt\dependencies"
)
NODE = Path(os.environ.get("SAFE_AGENT_NODE", DEPENDENCY_ROOT / "node" / "bin" / "node.exe"))
BUILDER = Path(__file__).with_suffix(".mjs")


def main() -> int:
    """Run the editable JavaScript slide builder using the supported runtime."""
    node_command = str(NODE) if NODE.is_file() else shutil.which("node")
    if not node_command:
        print(
            "Node.js was not found. Set SAFE_AGENT_NODE to a Node.js executable "
            "compatible with @oai/artifact-tool.",
            file=sys.stderr,
        )
        return 2

    env = os.environ.copy()
    env.setdefault(
        "ARTIFACT_TOOL_PATH",
        str(DEPENDENCY_ROOT / "node" / "node_modules" / "@oai" / "artifact-tool" / "dist" / "artifact_tool.mjs"),
    )
    env.setdefault("PRESENTATION_PYTHON", str(DEPENDENCY_ROOT / "python" / "python.exe"))
    return subprocess.run([node_command, str(BUILDER)], cwd=PROJECT_ROOT, env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
