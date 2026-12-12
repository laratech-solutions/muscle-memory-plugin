"""Revisa la estructura del plugin sin red: JSON válidos, nombres y frontmatter de las skills.

Uso: python scripts/validar.py   (desde la raíz del repo)
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MCP_URL = "https://api.musclememory.co/mcp"


def frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    return out


def main() -> int:
    errs: list[str] = []
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    mcp = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))

    if not KEBAB.match(plugin.get("name", "")):
        errs.append("plugin.json: name debe ir en kebab-case")
    if not plugin.get("version"):
        errs.append("plugin.json: falta version")
    names = [p.get("name") for p in market.get("plugins", [])]
    if plugin.get("name") not in names:
        errs.append("marketplace.json: no lista el plugin de plugin.json")
    for p in market.get("plugins", []):
        if "version" in p:
            errs.append(f"marketplace.json: {p['name']} no lleva version (manda la de plugin.json)")
    for key in ("name", "owner", "plugins"):
        if key not in market:
            errs.append(f"marketplace.json: falta {key}")

    servers = mcp.get("mcpServers", {})
    if servers.get("muscle-memory") != {"type": "http", "url": MCP_URL}:
        errs.append(f".mcp.json: muscle-memory debe ser http a {MCP_URL}, sin headers ni API keys")
    if re.search(r"mm_[A-Za-z0-9]", json.dumps(mcp)):
        errs.append(".mcp.json: parece traer una API key")

    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    if not skills:
        errs.append("no hay skills")
    for d in skills:
        f = d / "SKILL.md"
        if not f.exists():
            errs.append(f"{d.name}: falta SKILL.md")
            continue
        fm = frontmatter(f.read_text(encoding="utf-8"))
        if fm.get("name") != d.name:
            errs.append(f"{d.name}: el name del frontmatter debe ser {d.name!r}")
        desc = fm.get("description", "")
        if not desc or len(desc) > 1024:
            errs.append(f"{d.name}: description vacía o de más de 1024 caracteres")

    for e in errs:
        print(f"✗ {e}", file=sys.stderr)
    if errs:
        return 1
    print(f"✓ plugin {plugin['name']} {plugin['version']}: {len(skills)} skills, conector {MCP_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
