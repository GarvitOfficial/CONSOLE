from __future__ import annotations
import re
import json
import difflib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from console.config import DOCS_DIR

def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "_", text)
    return text.strip("_") or "doc"

class DocStore:
    def __init__(self, docs_dir: Optional[Path | str] = None):
        self.docs_dir = Path(docs_dir or DOCS_DIR)
        self.versions_dir = self.docs_dir / "versions"
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    def _meta_path(self, doc_id: str) -> Path:
        return self.versions_dir / doc_id / "meta.json"

    def _read_meta(self, doc_id: str) -> Dict[str, Any]:
        path = self._meta_path(doc_id)
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"doc_id": doc_id, "versions": []}

    def _write_meta(self, doc_id: str, meta: Dict[str, Any]) -> None:
        path = self._meta_path(doc_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

    def create_doc(self, title: str, content: str, doc_id: Optional[str] = None) -> Dict[str, Any]:
        target_id = slugify(doc_id or title)
        doc_path = self.docs_dir / f"{target_id}.md"
        now = datetime.now(timezone.utc).isoformat()

        # Format initial markdown
        formatted_content = content
        if not formatted_content.startswith("# "):
            formatted_content = f"# {title}\n\n{content.strip()}\n"

        # Write current doc
        with open(doc_path, "w", encoding="utf-8") as f:
            f.write(formatted_content)

        # Write version 1
        ver_dir = self.versions_dir / target_id
        ver_dir.mkdir(parents=True, exist_ok=True)
        v1_path = ver_dir / "v1.md"
        with open(v1_path, "w", encoding="utf-8") as f:
            f.write(formatted_content)

        meta = {
            "doc_id": target_id,
            "title": title,
            "current_version": 1,
            "created_at": now,
            "updated_at": now,
            "versions": [
                {
                    "version": 1,
                    "timestamp": now,
                    "word_count": len(formatted_content.split()),
                    "diff_summary": "Initial document creation",
                }
            ],
        }
        self._write_meta(target_id, meta)

        return {
            "doc_id": target_id,
            "title": title,
            "version": 1,
            "path": str(doc_path),
            "word_count": len(formatted_content.split()),
            "status": "created",
        }

    def get_doc(self, doc_id: str) -> Optional[Dict[str, Any]]:
        path = self.docs_dir / f"{doc_id}.md"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        meta = self._read_meta(doc_id)
        return {
            "doc_id": doc_id,
            "title": meta.get("title", doc_id),
            "version": meta.get("current_version", 1),
            "content": content,
            "updated_at": meta.get("updated_at"),
            "word_count": len(content.split()),
        }

    def edit_section(self, doc_id: str, section: str, new_content: str) -> Dict[str, Any]:
        doc = self.get_doc(doc_id)
        if not doc:
            raise FileNotFoundError(f"Document with id '{doc_id}' not found")

        old_content = doc["content"]
        meta = self._read_meta(doc_id)
        current_version = meta.get("current_version", 1)
        next_version = current_version + 1

        # Replace or append section
        # Match ## Section or # Section or ### Section
        pattern = re.compile(
            rf"(^|\n)(#+\s+{re.escape(section)}\s*\n)(.*?)(?=(\n#+\s+|\Z))",
            re.DOTALL,
        )

        if pattern.search(old_content):
            def _repl(m: re.Match[str]) -> str:
                return f"{m.group(1)}{m.group(2)}{new_content.strip()}\n"
            updated_content = pattern.sub(_repl, old_content, count=1)
        else:
            # Append as new section
            updated_content = f"{old_content.rstrip()}\n\n## {section}\n\n{new_content.strip()}\n"

        # Compute diff
        diff_lines = list(
            difflib.unified_diff(
                old_content.splitlines(),
                updated_content.splitlines(),
                fromfile=f"v{current_version}.md",
                tofile=f"v{next_version}.md",
                lineterm="",
            )
        )
        diff_summary = f"Edited section '{section}': {len(diff_lines)} diff lines"

        now = datetime.now(timezone.utc).isoformat()
        # Save updated main file
        doc_path = self.docs_dir / f"{doc_id}.md"
        with open(doc_path, "w", encoding="utf-8") as f:
            f.write(updated_content)

        # Save new version file
        ver_dir = self.versions_dir / doc_id
        ver_dir.mkdir(parents=True, exist_ok=True)
        new_ver_path = ver_dir / f"v{next_version}.md"
        with open(new_ver_path, "w", encoding="utf-8") as f:
            f.write(updated_content)

        # Update metadata
        meta["current_version"] = next_version
        meta["updated_at"] = now
        meta["versions"].append(
            {
                "version": next_version,
                "timestamp": now,
                "section_edited": section,
                "word_count": len(updated_content.split()),
                "diff_summary": diff_summary,
            }
        )
        self._write_meta(doc_id, meta)

        return {
            "doc_id": doc_id,
            "section": section,
            "version": next_version,
            "diff_summary": diff_summary,
            "diff": "\n".join(diff_lines[:30]),
            "status": "updated",
        }

    def version_history(self, doc_id: str) -> Dict[str, Any]:
        meta = self._read_meta(doc_id)
        if not meta.get("versions"):
            path = self.docs_dir / f"{doc_id}.md"
            if not path.exists():
                raise FileNotFoundError(f"Document with id '{doc_id}' not found")
        return {
            "doc_id": doc_id,
            "title": meta.get("title", doc_id),
            "current_version": meta.get("current_version", 1),
            "total_versions": len(meta.get("versions", [])),
            "history": meta.get("versions", []),
        }

    def list_docs(self) -> List[Dict[str, Any]]:
        docs = []
        for file in self.docs_dir.glob("*.md"):
            doc_id = file.stem
            meta = self._read_meta(doc_id)
            content = file.read_text(encoding="utf-8")
            
            # Extract section headings
            headings = [h.strip("# \t") for h in re.findall(r"^#+\s+(.+)$", content, re.MULTILINE)]
            docs.append(
                {
                    "doc_id": doc_id,
                    "title": meta.get("title", headings[0] if headings else doc_id),
                    "version": meta.get("current_version", 1),
                    "updated_at": meta.get("updated_at"),
                    "word_count": len(content.split()),
                    "sections": headings,
                }
            )
        return sorted(docs, key=lambda x: x.get("updated_at") or "", reverse=True)
