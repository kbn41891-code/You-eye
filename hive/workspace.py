"""Project workspace: a git repository per project (master concept §12, version control).

Every build and repair is a commit authored by the agent that made it, so the history shows
who changed what. Competing builds live side by side under builds/<agent>/.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "project"


class Workspace:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        if not (self.root / ".git").exists():
            self._git("init", "-q", "-b", "main")
            (self.root / ".gitignore").write_text("record.sqlite\nartifacts.sqlite\nartifacts/\n")
            self.commit("controller", "Create project workspace")

    def _git(self, *args) -> str:
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def write(self, rel: str, content: str | bytes) -> Path:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content.encode() if isinstance(content, str) else content)
        return p

    def commit(self, agent: str, message: str) -> str:
        self._git("add", "-A")
        if not self._git("status", "--porcelain").strip():
            return self.head()
        self._git("-c", f"user.name={agent}", "-c", f"user.email={slugify(agent)}@agents.local",
                  "commit", "-q", "-m", message)
        return self.head()

    def head(self) -> str:
        try:
            return self._git("rev-parse", "--short", "HEAD").strip()
        except subprocess.CalledProcessError:
            return ""
