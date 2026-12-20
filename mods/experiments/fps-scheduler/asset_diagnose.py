"""Read-only inventory of relevant BFME definitions; archive entries are never extracted."""
import argparse
import json
import os
import re
import stat
import struct
from pathlib import Path, PureWindowsPath

MAX_ENTRIES = 100000
MAX_INI = 4 * 1024 * 1024
MAX_SCAN = 96 * 1024 * 1024
DEFINITION = re.compile(r"^(Object|ChildObject|Weapon|FXList|ParticleSystem|LightDefinition)\s+(\S+)(?:\s+(\S+))?", re.I)
FIELD = re.compile(r"^\s*(\w+)\s*=\s*(.+)")
INTEREST = re.compile(r"animation|weapon|blend|shader|texture|material|light|fx|particle|delay|duration|damage|speed|model|condition|draw|construction|build", re.I)


def plain(path):
    for entry in (path, *path.parents):
        mode = entry.lstat()
        if stat.S_ISLNK(mode.st_mode) or getattr(mode, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Verknüpfung wird übersprungen: {entry.name}")
    return path


def archive_entries(file):
    size = os.fstat(file.fileno()).st_size
    header = file.read(16)
    if len(header) != 16 or header[:4] not in (b"BIG4", b"BIGF"):
        raise ValueError("kein unterstützter BIG-Header")
    count, end = struct.unpack_from(">II", header, 8)
    if not 16 <= end <= min(size, 16 * 1024 * 1024) or count > MAX_ENTRIES:
        raise ValueError("BIG-Index außerhalb der Grenzen")
    table = file.read(end - 16)
    entries = []
    cursor = 0
    for _ in range(count):
        if len(table)-cursor < 9:
            raise ValueError("abgeschnittener BIG-Eintrag")
        offset, length = struct.unpack_from(">II", table, cursor)
        nul = table.find(b"\0", cursor+8, cursor+8+512)
        if nul < 0:
            raise ValueError("fehlender BIG-Namensabschluss")
        name = table[cursor+8:nul].decode("latin1")
        path = PureWindowsPath(name)
        if (not path.parts or path.anchor or ".." in path.parts or ":" in name or
                offset < end or offset > size or length > size-offset):
            raise ValueError("unsicherer BIG-Pfad oder Datenbereich")
        entries.append((name.replace("\\", "/"), offset, length))
        cursor = nul+1
    return entries


def w3d_animation_headers(file, offset, length):
    """Read only fixed-size animation headers, within the archive member."""
    result = []
    remaining_chunks = 4096

    def scan(start, end, animation=False):
        nonlocal remaining_chunks
        while start+8 <= end and remaining_chunks:
            remaining_chunks -= 1
            file.seek(start)
            header = file.read(8)
            if len(header)!=8:
                raise ValueError("abgeschnittener W3D-Chunk")
            kind, size = struct.unpack("<II",header)
            size &= 0x7fffffff
            start += 8
            if size>end-start:
                raise ValueError("W3D-Chunk außerhalb des Asset-Eintrags")
            if kind in (0x200,0x280) and not animation:
                scan(start,start+size,True)
            if kind in (0x201,0x281) and animation:
                if size<44:
                    raise ValueError("abgeschnittener W3D-Animationsheader")
                data = file.read(44)
                if len(data)!=44:
                    raise ValueError("abgeschnittener W3D-Animationsheader")
                version, name, hierarchy, frames, rate = struct.unpack("<I16s16sII",data)
                compression = rate >> 16 if kind==0x281 else None
                if kind==0x281:
                    rate &= 0xffff
                result.append({"name":name.partition(b"\0")[0].decode("latin1"),
                               "hierarchy":hierarchy.partition(b"\0")[0].decode("latin1"),
                               "frames":frames,"fps":rate or None,"version":version,
                               "compression_flavor":compression})
            start += size

    scan(offset,offset+length)
    return result


def definitions(text, source):
    current = None
    state = None
    for raw in text.splitlines():
        line = raw.split(";",1)[0].strip()
        match = DEFINITION.match(line)
        if match and not raw[:1].isspace():
            if current:
                yield current
            kind, name, parent = match.groups()
            current = dict(kind=kind, name=name, source=source,
                           parent=parent if kind.casefold()=="childobject" else None, fields=[])
            state = None
        elif current and line.casefold() == "end" and not raw[:1].isspace():
            yield current
            current = None
        elif current:
            if re.match(r"(Default)?(AnimationState|WeaponSet|TransitionState|ModelConditionState)\b", line, re.I):
                state = line
            field = FIELD.match(line)
            if field and INTEREST.search(field[1]) and len(current["fields"])<750:
                current["fields"].append(dict(name=field[1], value=field[2][:256], state=state))
    if current:
        yield current


def diagnose(root):
    root = plain(root.absolute())
    if not (root/"lotrbfme.exe").is_file():
        raise ValueError("lotrbfme.exe fehlt im angegebenen Verzeichnis")
    archives, records, warnings = [], [], []
    w3d_index = {}
    total = 0
    candidates = sorted(p for p in root.iterdir() if p.suffix.lower()==".big")
    for path in candidates[:128]:
        try:
            with plain(path).open("rb") as file:
                entries = archive_entries(file)
                archives.append({"name": path.name, "entries": len(entries)})
                for name, offset, length in entries:
                    folded = name.casefold()
                    if folded.endswith(".w3d") and len(w3d_index)<65536:
                        clip = Path(name).stem.casefold()
                        hits = w3d_index.setdefault(clip, [])
                        if len(hits)<16:
                            hits.append((path,name,offset,length))
                    relevant = (folded.startswith("data/ini/") or "moria" in folded)
                    if not (relevant and folded.endswith(".ini")):
                        continue
                    if length>MAX_INI or total+length>MAX_SCAN:
                        warnings.append(f"INI-Leselimit: {path.name}:{name}")
                        continue
                    total += length
                    file.seek(offset)
                    data = file.read(length)
                    if len(data)!=length:
                        raise ValueError("Archiv wurde beim Lesen verändert")
                    records.extend(definitions(data.decode("latin1"),f"{path.name}:{name}"))
        except (ValueError,OSError) as exc:
            warnings.append(f"{path.name}: {exc}")
    for base in (root/"data"/"ini", root/"maps"):
        if not base.exists():
            continue
        try:
            plain(base)
        except (ValueError, OSError) as exc:
            warnings.append(str(exc))
            continue
        for directory, folders, files in os.walk(base, followlinks=False):
            def allowed(folder):
                try:
                    plain(Path(directory)/folder)
                    return True
                except (ValueError,OSError):
                    return False
            folders[:] = [f for f in folders if allowed(f)]
            for name in files:
                source = Path(directory)/name
                relative = source.relative_to(root).as_posix()
                if not name.lower().endswith(".ini") or (base.name=="maps" and "moria" not in relative.casefold()):
                    continue
                try:
                    with plain(source).open("rb") as file:
                        size = os.fstat(file.fileno()).st_size
                        if size>MAX_INI or total+size>MAX_SCAN:
                            warnings.append(f"INI-Leselimit: {relative}")
                            continue
                        data = file.read(size)
                        total += size
                    records.extend(definitions(data.decode("latin1"),relative))
                except (ValueError,OSError) as exc:
                    warnings.append(f"{relative}: {exc}")
    by_name = {}
    for record in records:
        by_name.setdefault(record["name"].casefold(), []).append(record)
    building_names = {name for name in by_name if re.fullmatch(r"gondor\w*farm\w*", name)}
    found = {name for name in by_name if "aragorn" in name or "gandalf" in name}
    found |= building_names
    for _ in range(3):
        targets = set()
        for name in found:
            for record in by_name[name]:
                targets.add((record["parent"] or "").casefold())
                for field in record["fields"]:
                    targets.update(x.casefold() for x in re.findall(r"[\w]+",field["value"]))
        found |= targets & by_name.keys()
        if len(found)>1500:
            warnings.append("Definitionsgraph begrenzt")
            break
    selected = [record for name in sorted(found)[:1500] for record in by_name[name]]
    clip_names = {Path(field["value"].split()[0]).stem.casefold()
                  for record in selected for field in record["fields"]
                  if field["name"].casefold()=="animationname" and field["value"].split()}
    clip_names |= {field["value"].split()[0].rsplit(".",1)[-1].casefold()
                   for record in selected for field in record["fields"]
                   if field["name"].casefold()=="animationname" and field["value"].split()}
    clip_names |= {name for name in w3d_index if any(token in name for token in
                  ("aragorn","gandalf","guarag","gugand","rugand","ruarag"))}
    building_models = {}
    for name in sorted(building_names)[:32]:
        refs = {field["value"].split()[0].casefold() for record in by_name[name]
                for field in record["fields"] if field["name"].casefold() == "model"
                and field["value"].split()}
        building_models[name] = {
            model: [f"{path.name}:{member}" for path, member, _, _ in
                    w3d_index.get(Path(model).stem, [])]
            for model in sorted(refs)[:64] if model != "none"
        }
    clips = {}
    for name in sorted(clip_names)[:512]:
        clips[name] = []
        for path,member,offset,length in w3d_index.get(name, []):
            try:
                with plain(path).open("rb") as file:
                    headers = w3d_animation_headers(file,offset,length)
                clips[name].append({"quelle":f"{path.name}:{member}","header":headers or None})
            except (ValueError,OSError) as exc:
                warnings.append(f"{path.name}:{member}: {exc}")
    return {"archive":archives, "definitionen":selected[:2000],
            "mehrdeutige_namen": sorted(n for n in found if len(by_name[n])>1),
            "w3d_kandidaten":clips, "g01_gehoeft_modelle":building_models, "warnungen":warnings[:200],
            "hinweise":[
                "Quellenkandidaten. Die effektive Ladepriorität bei Konflikten ist unbekannt.",
                "G-01: Gehöft- und Baumodell-Kandidaten. Karte, Bauphase und Bildschirmposition separat festhalten.",
                "Leere W3D-Zuordnung oder Header null bedeutet unbekannt. Reale Trefferzeiten brauchen Laufzeitdaten.",
                "Nur lokale Metadaten und Definitionen. Keine Extraktion und kein Upload.",
            ]}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("installation", type=Path, nargs="?",
                        default=Path(os.environ.get("LOCALAPPDATA","."))/"Open-BFME-Modern"/"Launcher-Original-Plus-1.0"/"Spiel")
    args = parser.parse_args()
    print(json.dumps(diagnose(args.installation), indent=2))
