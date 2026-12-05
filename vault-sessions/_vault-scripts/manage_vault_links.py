"""
Manage navigation links for all topics (INDEX, graph hub, cross-links) for Obsidian + GitHub.

Run this after every new note or session you add anywhere in the vault (any topic).
Link maps follow each topic's folder structure; Cloud CWL lessons are auto-discovered.

Does not edit study note bodies — only INDEX.md, GRAPH-VIEW.md, Cloud README indexes,
and optional audit report.

Usage (prefer the wrapper at vault root):
    python vault-sessions/sync_vault_links.py
    python vault-sessions/sync_vault_links.py --audit-only
    python vault-sessions/sync_vault_links.py --no-audit

Or from _vault-scripts:
    python manage_vault_links.py [--audit-only] [--no-audit]
"""
from __future__ import annotations

import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

import generate_topic_indexes as idx

ROOT = idx.ROOT
TOPICS = idx.TOPICS
SKIP_DIRS = idx.SKIP_DIRS | {".obsidian"}
SKIP_ORPHAN_NAMES = frozenset({"INDEX.md", "README.md"})
HUB_ROOT_NAMES = frozenset(
    {"README.md", "INDEX.md", "GRAPH-VIEW.md", "USER-GUIDE.md", "LINK-STRUCTURE.md"}
)

MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def write_graph_view() -> Path:
    """Regenerate GRAPH-VIEW.md — central node for Obsidian global graph."""
    graph_file = ROOT / "GRAPH-VIEW.md"
    lines = [
        "---",
        "tags:",
        "  - vault-hub",
        "---",
        "",
        "# Graph view hub",
        "",
        "Auto-maintained by `vault-sessions/sync_vault_links.py`.",
        "",
        "Each topic **INDEX** links to its lessons; INDEX files cross-link and connect here "
        "for Obsidian **global graph** structure.",
        "",
        "Graph colors & filter: `.obsidian/graph.json` "
        f"(`-path:vault-sessions -path:attachments`).",
        "",
        "## Study topics (INDEX hubs)",
        "",
    ]
    for topic in TOPICS:
        target = ROOT / topic / "INDEX.md"
        lines.append(idx.md_link(graph_file, target, f"{topic} — INDEX"))
    lines.extend(["", "## Topic landing pages", ""])
    for topic in TOPICS:
        readme = ROOT / topic / "README.md"
        if readme.is_file():
            lines.append(idx.md_link(graph_file, readme, f"{topic} — README"))
    lines.extend(
        [
            "",
            "## Meta",
            "",
            idx.md_link(graph_file, ROOT / "README.md", "Vault hub"),
            idx.md_link(graph_file, ROOT / "USER-GUIDE.md", "User guide"),
            "",
            "## Maintenance",
            "",
            "Regenerate links after adding or moving notes:",
            "",
            "```",
            f'python "{ROOT / "vault-sessions" / "sync_vault_links.py"}"',
            "```",
            "",
        ]
    )
    graph_file.write_text("\n".join(lines), encoding="utf-8")
    return graph_file


def write_link_structure() -> Path:
    """Summary map of hub → topic → note counts (navigation metadata)."""
    out = ROOT / "LINK-STRUCTURE.md"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "---",
        "tags:",
        "  - vault-hub",
        "  - vault-meta",
        "---",
        "",
        "# Link structure map",
        "",
        f"_Generated {ts} by `manage_vault_links.py`._",
        "",
        "## Hub layers",
        "",
        "1. [GRAPH-VIEW.md](GRAPH-VIEW.md) → every topic INDEX",
        "2. `<Topic>/INDEX.md` → lessons in that topic (+ other topic INDEX cross-links)",
        "3. Study `.md` files (content; link via INDEX, not edited by script)",
        "",
        "## Topics",
        "",
        "| Topic | INDEX | Notes (excl. INDEX/README) | INDEX coverage |",
        "| --- | --- | ---: | ---: |",
    ]
    for topic in TOPICS:
        topic_root = ROOT / topic
        index_path = topic_root / "INDEX.md"
        notes = list(iter_topic_notes(topic))
        linked = len(parse_index_targets(index_path)) if index_path.is_file() else 0
        count = len(notes)
        pct = f"{100 * linked // count}%" if count else "—"
        rel_index = os.path.relpath(index_path, ROOT).replace("\\", "/")
        lines.append(f"| {topic} | [{rel_index}]({rel_index.replace(' ', '%20')}) | {count} | {pct} |")
    lines.extend(
        [
            "",
            "## Custom course outlines",
            "",
            "- **Cloud Security** — MODULE outline discovered from `CWL/Cloud Security Fundamentals/` folders",
            "- **AD-PenTest** — may omit deep paths on Windows; see AD `AD PenTesting.md` TOC",
            "",
        ]
    )
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def iter_topic_notes(topic: str) -> list[Path]:
    topic_root = ROOT / topic
    if not topic_root.is_dir():
        return []
    found: list[Path] = []

    def walk(base: Path) -> None:
        try:
            with os.scandir(base) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in SKIP_DIRS or entry.name.startswith("."):
                            continue
                        walk(Path(entry.path))
                    elif entry.name.endswith(".md") and entry.name not in SKIP_ORPHAN_NAMES:
                        found.append(Path(entry.path))
        except OSError:
            pass

    if topic == "AD-PenTest":
        walk(topic_root)
    else:
        for p in topic_root.rglob("*.md"):
            if p.name in SKIP_ORPHAN_NAMES:
                continue
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            found.append(p)
    return sorted(set(found))


def parse_index_targets(index_path: Path) -> set[Path]:
    """Resolve .md URLs linked from an INDEX file."""
    if not index_path.is_file():
        return set()
    text = index_path.read_text(encoding="utf-8", errors="replace")
    targets: set[Path] = set()
    base = index_path.parent
    for m in MD_LINK_RE.finditer(text):
        href = m.group(1).strip()
        if href.startswith("http://") or href.startswith("https://"):
            continue
        path_part = href.split("#", 1)[0]
        if not path_part.lower().endswith(".md"):
            continue
        decoded = unquote(path_part)
        resolved = (base / decoded).resolve()
        try:
            resolved.relative_to(ROOT.resolve())
        except ValueError:
            continue
        if resolved.is_file():
            targets.add(resolved)
    return targets


def run_audit() -> tuple[str, int]:
    """List study notes not linked from their topic INDEX (graph orphans)."""
    lines: list[str] = [
        f"Vault link audit — {datetime.now(timezone.utc).isoformat()}",
        f"Root: {ROOT}",
        "",
    ]
    total_orphans = 0
    for topic in TOPICS:
        index_path = ROOT / topic / "INDEX.md"
        notes = iter_topic_notes(topic)
        linked = parse_index_targets(index_path)
        linked_resolved = {t.resolve() for t in linked}
        orphans = [p for p in notes if p.resolve() not in linked_resolved]
        in_index = sum(1 for n in notes if n.resolve() in linked_resolved)
        lines.append(f"## {topic}")
        lines.append(f"Notes: {len(notes)} | Linked from INDEX: {in_index}")
        if not index_path.is_file():
            lines.append("WARNING: missing INDEX.md — run without --audit-only")
        if orphans:
            total_orphans += len(orphans)
            lines.append(f"Orphans ({len(orphans)}):")
            for p in orphans[:40]:
                lines.append(f"  - {p.relative_to(ROOT)}")
            if len(orphans) > 40:
                lines.append(f"  ... and {len(orphans) - 40} more")
        else:
            lines.append("Orphans: none")
        lines.append("")
    lines.append(f"Total orphans (all topics): {total_orphans}")
    report = "\n".join(lines)
    report_path = ROOT / "vault-sessions" / "_vault-scripts" / "link_audit_report.txt"
    report_path.write_text(report, encoding="utf-8")
    return report, total_orphans


def regenerate_indexes() -> None:
    idx.main()


def sync_cloud_navigation_files() -> None:
    """Refresh CWL README files from on-disk Cloud lesson structure."""
    topic_root = ROOT / "Cloud Security"
    if not topic_root.is_dir():
        return
    modules = idx.discover_cloud_cwl_modules(topic_root)

    def outline_lines(index_file: Path, indent_nested: bool) -> list[str]:
        out = ["", "## CWL → Cloud Security Fundamentals", ""]
        for module_title, lessons in modules:
            out.append(f"- **{module_title}**")
            for rel_path, label in lessons:
                target = topic_root / rel_path
                line = idx.md_link(index_file, target, label)
                if indent_nested:
                    line = line.replace("- ", "    - ", 1)
                out.append(line)
            out.append("")
        return out

    cwl_readme = topic_root / "CWL" / "README.md"
    cwl_lines = [
        "# CWL → Cloud Security Fundamentals",
        "",
        "Course index for [Cloud Security Fundamentals](Cloud%20Security%20Fundamentals/).",
        "",
        "_Auto-updated by `manage_vault_links.py` when you add Cloud lessons._",
        *outline_lines(cwl_readme, True),
        "---",
        "",
        idx.md_link(cwl_readme, topic_root / "README.md", "Cloud Security landing"),
        idx.md_link(cwl_readme, topic_root / "INDEX.md", "Cloud Security INDEX"),
        "",
    ]
    cwl_readme.write_text("\n".join(cwl_lines), encoding="utf-8")

    topic_readme = topic_root / "README.md"
    topic_lines = [
        "# Cloud Security",
        "",
        "Notes for **CWL Cloud Security Fundamentals** and related cloud security practice.",
        "",
        "## Navigation",
        "",
        idx.md_link(topic_readme, topic_root / "INDEX.md", "Cloud Security — INDEX"),
        idx.md_link(topic_readme, topic_root / "Cloud Notes.md", "Cloud Notes"),
        idx.md_link(topic_readme, topic_root / "CWL" / "README.md", "CWL course index"),
        idx.md_link(topic_readme, ROOT / "README.md", "Vault hub"),
        idx.md_link(topic_readme, ROOT / "USER-GUIDE.md", "User guide"),
        *outline_lines(topic_readme, True),
        "## Images",
        "",
        "Course screenshots live under `attachments/Cloud Security/CWL-CSF/`.",
        "",
    ]
    topic_readme.write_text("\n".join(topic_lines), encoding="utf-8")

    mod2_readme = (
        topic_root
        / "CWL"
        / "Cloud Security Fundamentals"
        / "2. AWS Security Fundamentals"
        / "README.md"
    )
    if mod2_readme.parent.is_dir():
        mod2_block = [
            "# Module 2 — AWS Security Fundamentals",
            "",
            "Part of [CWL → Cloud Security Fundamentals](../../README.md).",
            "",
            "_Auto-updated by `manage_vault_links.py`._",
            "",
        ]
        for module_title, lessons in modules:
            if module_title != idx.CLOUD_MODULE_2_TITLE:
                continue
            mod2_block.append(f"- **{module_title}**")
            for rel_path, label in lessons:
                target = topic_root / rel_path
                mod2_block.append(
                    idx.md_link(mod2_readme, target, label).replace("- ", "    - ", 1)
                )
            break
        mod2_readme.write_text("\n".join(mod2_block) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage vault INDEX/graph links for Obsidian structure.")
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Only write link_audit_report.txt (do not regenerate INDEX/GRAPH)",
    )
    parser.add_argument("--no-audit", action="store_true", help="Skip orphan audit report")
    parser.add_argument(
        "--no-structure",
        action="store_true",
        help="Skip LINK-STRUCTURE.md generation",
    )
    args = parser.parse_args()

    if args.audit_only:
        report, n = run_audit()
        print(report)
        print(f"\nWrote link_audit_report.txt ({n} orphans)")
        return

    print("Syncing vault links (run after every new note / session)...")
    sync_cloud_navigation_files()
    print("Synced Cloud Security CWL README indexes")
    regenerate_indexes()
    graph = write_graph_view()
    print(f"Wrote {graph.relative_to(ROOT)}")

    if not args.no_structure:
        struct = write_link_structure()
        print(f"Wrote {struct.relative_to(ROOT)}")

    if not args.no_audit:
        report, n = run_audit()
        print(f"Wrote vault-sessions/_vault-scripts/link_audit_report.txt ({n} orphans)")
        if n:
            print("Tip: orphans still appear in Obsidian if you enable 'Show orphans' in graph.")


if __name__ == "__main__":
    main()