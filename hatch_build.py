"""Validate the standalone template for both source and wheel builds."""

import runpy
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        root = Path(self.root)
        source = root / "src/global_instructions_manager/codex-global.md"
        manager = runpy.run_path(
            str(root / "src/global_instructions_manager/global_agents.py")
        )
        # Check the template itself. Links and {{HOME}} depend on the end user's home.
        manager["_source_bytes"](str(source))
