"""Revisa la estructura de los plugins sin red: JSON válidos, nombres y frontmatter de las skills.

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


def check_skills(folder: pathlib.Path, errs: list[str]) -> int:
    skills = sorted(p for p in (folder / "skills").iterdir() if p.is_dir())
    if not skills:
        errs.append(f"{folder.name}: no hay skills")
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
    return len(skills)


def check_directory_files(folder: pathlib.Path, errs: list[str]) -> None:
    """El directorio de Claude no acepta código de organizaciones sin verificar."""
    allowed = {".claude-plugin/plugin.json", ".claude-plugin/icon.png", ".mcp.json", "LICENSE", "README.md"}
    for f in sorted(p for p in folder.rglob("*") if p.is_file()):
        rel = f.relative_to(folder).as_posix()
        if rel not in allowed and not re.fullmatch(r"skills/[a-z0-9-]+/(?:[a-z0-9-]+/)*[A-Za-z0-9-]+\.md", rel):
            errs.append(f"{folder.name}/{rel}: el directorio de Claude no acepta este archivo")


def main() -> int:
    errs: list[str] = []
    done: list[str] = []
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    for key in ("name", "owner", "plugins"):
        if key not in market:
            errs.append(f"marketplace.json: falta {key}")
    listed = {p["name"]: p for p in market.get("plugins", [])}
    folders = sorted(p for p in (ROOT / "plugins").iterdir() if p.is_dir())
    if set(listed) != {f.name for f in folders}:
        errs.append("marketplace.json: los plugins no coinciden con las carpetas de plugins/")

    for folder in folders:
        plugin = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        name = plugin.get("name", "")
        if name != folder.name or not KEBAB.match(name):
            errs.append(f"{folder.name}: name debe ser el de la carpeta, en kebab-case")
        if not plugin.get("version"):
            errs.append(f"{folder.name}: falta version")
        entry = listed.get(folder.name, {})
        if entry.get("source") != f"./plugins/{folder.name}":
            errs.append(f"marketplace.json: source de {folder.name} debe ser ./plugins/{folder.name}")
        if "version" in entry:
            errs.append(f"marketplace.json: {folder.name} no lleva version (manda la de plugin.json)")
        for f in ("README.md", "LICENSE"):
            if not (folder / f).exists():
                errs.append(f"{folder.name}: falta {f}")
        done.append(f"{name} {plugin.get('version')} ({check_skills(folder, errs)} skills)")

    main_plugin = ROOT / "plugins/muscle-memory"
    mcp = json.loads((main_plugin / ".mcp.json").read_text(encoding="utf-8"))
    if mcp != {"mcpServers": {"muscle-memory": {"type": "http", "url": MCP_URL}}}:
        errs.append(f".mcp.json: solo muscle-memory, http a {MCP_URL}, sin headers ni API keys")
    check_directory_files(main_plugin, errs)

    for e in errs:
        print(f"✗ {e}", file=sys.stderr)
    if errs:
        return 1
    print("✓ " + " · ".join(done) + f" · conector {MCP_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
