"""Static inventory of the pinned Farbrausch checkout. Never runs upstream code."""
import csv
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

REV = "8c8f82c2ae01133370e649bbc05916e7aceecadd"
ROOTS = ("werkkzeug3", "altona_wz4", "v2")
SOURCE = {".cpp", ".h", ".hpp", ".c", ".inl", ".inc", ".asm", ".ops", ".asc", ".psh", ".vsh"}
OUT = Path(__file__).parent


def scan(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args])

    if git("rev-parse", "HEAD").decode().strip() != REV or git("diff", "HEAD", "--name-only", "--", *ROOTS):
        raise SystemExit("Expected an unmodified checkout of " + REV)
    paths = sorted(p.decode() for p in git("ls-files", "-z", "--", *ROOTS).split(b"\0") if p)
    projects = []
    with (OUT/"inventory.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["path", "bytes", "source_lines", "windows_api", "asm", "includes"])
        for name in paths:
            path = repo/name
            size = path.stat().st_size
            if path.suffix.lower() == ".vcxproj":
                xml = ET.parse(path)
                edges = [n.attrib["Include"].replace("\\", "/").split("/")[-1]
                         for n in xml.findall(".//{*}ProjectReference")]
                tools = sorted({n.tag.split("}")[-1] for n in xml.iter()
                                if "Include" in n.attrib and n.tag.split("}")[-1] in
                                {"CustomBuild", "NASM", "MASM"}})
                libs = sorted({lib.lower() for n in xml.findall(".//{*}AdditionalDependencies")
                               for lib in (n.text or "").split(";") if lib.lower().endswith(".lib")})
                projects.append([name, " ".join(edges), " ".join(tools), " ".join(libs)])
            if path.suffix.lower() not in SOURCE:
                writer.writerow([name, size, "", "", "", ""])
                continue
            text = path.read_bytes().decode("latin1")
            includes = sorted(set(re.findall(r'^\s*#\s*include\s*["<]([^">\n]+)', text, re.M)))
            win = bool(re.search(r'\b(HWND|WINAPI|Direct3D|windows\.h|d3d9\.h|dsound\.h)\b', text, re.I))
            asm = path.suffix.lower() == ".asm" or bool(re.search(r'\b_+asm\b', text))
            writer.writerow([name, size, len(text.splitlines()), int(win), int(asm), " ".join(includes)])
    with (OUT/"projects.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["project", "references", "custom_tools", "explicit_libraries"])
        writer.writerows(projects)


if __name__ == "__main__":
    scan(Path(sys.argv[1]))
