"""Give every shipped browser file a version taken from its content.

A changed file gets a new address, and so does every file that loads it. Browsers then never mix old and new parts.
"""
from hashlib import sha256
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
MODULE = re.compile(r'(\bfrom\s+"|\bimport\s*\(\s*"|\bimport\s+")(\./[\w./-]+\.js)(?:\?v=\w+)?(")')
PAGE = re.compile(r'((?:href|src)=")(browser/[\w./-]+\.(?:css|js))(?:\?v=\w+)?(")')


def digest(*parts):
    total = sha256()
    for part in parts:
        total.update(sha256(part).digest())
    return total.hexdigest()[:8]


def archive_digest(path):
    """Compressed bytes differ between zlib versions, so only names and contents count."""
    with ZipFile(path) as archive:
        return digest(*(part for name in archive.namelist() for part in (name.encode(), archive.read(name)))).encode()


def versioned(root=ROOT):
    """New text of index.html and of each module that is reachable from it."""
    browser = root/"browser"
    texts, versions, active = {}, {}, []

    def version(path):
        if path in versions:
            return versions[path]
        if path in active:
            raise ValueError("Modules import each other: " + " → ".join(p.name for p in (*active, path)))
        active.append(path)
        content = path.read_text(encoding="utf-8")
        if path.suffix == ".js":
            content = MODULE.sub(lambda match: f"{match[1]}{match[2]}?v={version((path.parent/match[2]).resolve())}{match[3]}",
                                 content)
        texts[path] = content
        parts = [content.encode()]
        if path == browser/"interface.js":
            # Its version is also the address of the worker and of the Python archive.
            parts += [(browser/"worker.js").read_bytes(), archive_digest(root/"runtime"/"atelier.zip")]
        active.pop()
        versions[path] = digest(*parts)
        return versions[path]

    page = root/"index.html"
    texts[page] = PAGE.sub(lambda match: f"{match[1]}{match[2]}?v={version(root/match[2])}{match[3]}",
                           page.read_text(encoding="utf-8"))
    return texts


def outdated(root=ROOT):
    return sorted(path.relative_to(root).as_posix() for path, text in versioned(root).items()
                  if path.read_text(encoding="utf-8") != text)


def update(root=ROOT):
    for path, text in versioned(root).items():
        if path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    if "--check" in sys.argv:
        stale = outdated()
        sys.exit("Versionen veraltet, bitte tools/build_runtime.py ausführen: " + ", ".join(stale) if stale else 0)
    update()
