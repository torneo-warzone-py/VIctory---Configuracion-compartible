"""Portable BASE10 launcher. Standard library only; no title runs on import/plan."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time
import tomllib

HERE = Path(__file__).resolve().parent
PIN = "829188e969ffd2907e5867c5d9aca29bd91cb1b6"
F10 = "f10c5d53d3f585d9e333190fd764436a76a53c0f5c99169aa118c1202e362712"
PRESETS = ("nativo", "dlss-quality", "dlss-quality-fg2", "todo-experimental")
SDK_FILES = ("sl.interposer.dll", "sl.common.dll", "sl.dlss.dll", "sl.dlss_g.dll",
             "sl.reflex.dll", "sl.pcl.dll", "nvngx_dlss.dll", "nvngx_dlssg.dll")
BASE = {
    "VICTORY_VRAM_IDLE_FIX": "1", "VICTORY_RAYMISS_KEEP": "1",
    "VICTORY_RAW_CAMERA_TRACE": "1", "VICTORY_POOL_STATS": "1",
    "VICTORY_PROCESS_MEMORY": "0", "VICTORY_RAM_IDLE_TRIM": "0",
    "VICTORY_MEMORY_TRACE": "0", "VICTORY_PROCESS_HEAPS": "0",
    "VICTORY_ALIAS_TARGETS": "0", "VICTORY_DYNAMIC_SLOTS": "393216",
}
IMAGE = {
    "VICTORY_AMBIENT": "0.8", "VICTORY_AMBIENT_AIR": "1.5",
    "VICTORY_WATER_LIGHT": "0", "VICTORY_CARD_AWAKE": "0",
    "VICTORY_AMBIENT_SPECULAR": "", "VICTORY_FPS_LINE": "1", "VICTORY_PANEL": "1",
    "VICTORY_MFG_UNLOCKER": "0", "VICTORY_FORCE_MFG_RTX40": "0",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def inside(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def reject_reparse_path(path: Path) -> None:
    # Python 3.11 has no Path.is_junction(); lstat attributes cover Windows junctions too.
    # Inspect before resolve(), which would hide a redirect in the original path.
    for current in (path, *path.parents):
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("El estado privado no admite enlaces/junctions")


def absolute(value: str, label: str, *, file=False, directory=False, no_reparse=False) -> Path:
    if not value:
        raise ValueError(f"Falta {label}; use argumento o config.usuario.toml")
    p = Path(value).expanduser()
    if not p.is_absolute():
        raise ValueError(f"{label} requiere ruta absoluta")
    if no_reparse:
        reject_reparse_path(p)
    p = p.resolve()
    if file and not p.is_file():
        raise ValueError(f"No existe archivo {label}: {p}")
    if directory and not p.is_dir():
        raise ValueError(f"No existe carpeta {label}: {p}")
    return p


def verify_binary(exe: Path) -> str:
    actual = digest(exe)
    if actual == F10:
        return "BASE10 F10 de referencia (hash coincidente)"
    receipt_path = exe.with_name(exe.name + ".base10.json")
    receipt = read_json(receipt_path) if receipt_path.is_file() else {}
    if not (receipt.get("schema_version") == 1 and receipt.get("upstream_commit") == PIN
            and receipt.get("executable_sha256") == actual
            and receipt.get("source_manifest_sha256") == digest(HERE / "fuente-base10.json")
            and receipt.get("patch_sha256") == digest(HERE / "patches/0001-base10.patch")):
        raise ValueError("EXE sin identidad BASE10: use F10 verificado o compile con compilar.ps1. "
                         "Un release oficial puede ignorar los flags locales.")
    return "Reconstrucción local BASE10 con recibo (no certificación de seguridad ni hash F10)"


def plan(config: dict, inherited: dict | None = None, *, check_binary=True) -> dict:
    allowed = {"victory_exe", "game_exe", "game_dir", "streamline_dir", "state_root", "preset", "rt_experimental"}
    if set(config) - allowed:
        raise ValueError("Claves de configuración desconocidas: " + ", ".join(sorted(set(config) - allowed)))
    preset = config.get("preset", "nativo")
    if preset not in PRESETS:
        raise ValueError("Perfil desconocido")
    rt_setting = config.get("rt_experimental", False)
    if not isinstance(rt_setting, bool):
        raise ValueError("rt_experimental debe ser true o false")
    rt = rt_setting or preset == "todo-experimental"
    dlss = "off" if preset == "nativo" else "quality"
    fg = 2 if preset in ("dlss-quality-fg2", "todo-experimental") else 0
    exe = absolute(config.get("victory_exe", ""), "victory_exe", file=True)
    game = absolute(config.get("game_exe", ""), "game_exe", file=True)
    game_dir = absolute(config.get("game_dir") or str(game.parent), "game_dir", directory=True)
    if exe == game or exe.suffix.lower() != ".exe" or game.suffix.lower() != ".exe":
        raise ValueError("Seleccione dos EXE distintos: VIctory y el juego propio")
    default_root = str(Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "VIctory-Base10-Compartida")
    root = absolute(config.get("state_root") or default_root, "state_root", no_reparse=True)
    # No game/source/package folder is used as mutable state.
    for protected in (HERE, exe.parent, game_dir, game.parent):
        if inside(root, protected) or inside(protected, root):
            raise ValueError("state_root debe ser una carpeta independiente del paquete, runtime y juego")
    for ancestor in (root, *root.parents):
        if (ancestor / ".victory-root").exists():
            raise ValueError("state_root no puede estar dentro de una fuente VIctory")
    identity = verify_binary(exe) if check_binary else "fixture sin ejecución"
    profile_id = preset + ("-rt" if rt and preset != "todo-experimental" else "")
    home = root / "profiles" / profile_id / "home"
    cache = root / "profiles" / profile_id / "cache"
    data = root / "data"  # Same local player's progress across presets; never seeded here.
    settings = dict(IMAGE)
    settings.update({"VICTORY_MENU_DLSS": dlss, "VICTORY_MENU_FRAMEGEN": str(fg),
                     "VICTORY_MENU_RES": "1440", "VICTORY_MENU_CONSOLE": "series-x",
                     "VICTORY_MENU_FG_TYPE": "dlss", "VICTORY_MENU_FPS": "1000",
                     "VICTORY_BVH_BUILDER": "1" if rt else "0"})
    env = {k: v for k, v in (os.environ if inherited is None else inherited).items()
           if not k.upper().startswith("VICTORY_")}
    paths = {"VICTORY_HOME": str(home), "VICTORY_DATA_DIR": str(data),
             "VICTORY_CACHE_DIR": str(cache), "VICTORY_GAME_DIR": str(game_dir),
             "VICTORY_CONFIG": str(home / "victory.toml")}
    switches = dict(BASE)
    switches.update(IMAGE)
    switches["VICTORY_BVH_BUILDER"] = "1" if rt else "0"
    sdk = None
    if dlss != "off":
        candidates = [config.get("streamline_dir"), str(exe.parent / "nvidia-sdk/Streamline/bin/x64"), str(exe.parent)]
        for candidate in candidates:
            if candidate:
                p = absolute(candidate, "streamline_dir")
                if all((p / name).is_file() for name in SDK_FILES):
                    sdk = p
                    break
        if sdk is None:
            raise ValueError("Falta SDK NVIDIA: streamline_dir debe contener las 8 DLL indicadas en README. "
                             "No se descarga ni instala automáticamente.")
        paths["VICTORY_STREAMLINE_DIR"] = str(sdk)
    if rt and not (game_dir / "XboxBvhBuilder.dll").is_file():
        raise ValueError("RT experimental requiere XboxBvhBuilder.dll en game_dir, del paquete propio del juego")
    env.update(paths)
    argv = [str(exe), "play", str(game), "--res", "1440", "--dlss", dlss, "--fg-type", "dlss", "--fps", "1000"]
    argv += ["--framegen", "2"] if fg else ["--no-framegen-ready"]
    # Set only actual switches; no broad copied environment/menu arguments.
    for k, v in sorted({**paths, **switches}.items()):
        argv += ["--set", k + "=" + v]
    return {"schema_version": 1, "preset": preset, "rt_experimental": rt,
            "identity": identity, "executable_sha256": digest(exe) if check_binary else None,
            "root": str(root), "home": str(home), "cache": str(cache), "data": str(data),
            "cwd": str(home), "argv": argv, "env": env, "settings": settings,
            "victory_environment": paths, "switches": switches,
            "warning": "RT experimental; caché fría y FG no equivalen a FPS renderizados. No se copian partidas."}


def game_running(game_name: str, runtime_name: str = "victory.exe") -> bool:
    if os.name != "nt":
        raise RuntimeError("Jugar/preparar requiere Windows")
    result = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", check=True, creationflags=0x08000000)
    import csv
    names = {row[0].casefold() for row in csv.reader(result.stdout.splitlines()) if row}
    return bool(names & {"victory.exe", runtime_name.casefold(), game_name.casefold()})


def assert_owned(root: Path) -> None:
    reject_reparse_path(root)
    marker = root / "base10-state.json"
    if root.exists():
        if not marker.is_file():
            if any(root.iterdir()):
                raise ValueError("state_root contiene archivos ajenos; elija una carpeta nueva")
        elif read_json(marker) != {"schema_version": 1, "owner": "VIctory-Base10-Compartida"}:
            raise ValueError("Marcador de estado incompatible")


def prepare(p: dict) -> None:
    root = Path(p["root"])
    assert_owned(root)
    root.mkdir(parents=True, exist_ok=True)
    marker = root / "base10-state.json"
    if not marker.exists():
        marker.write_text(json.dumps({"schema_version": 1, "owner": "VIctory-Base10-Compartida"}), encoding="utf-8")
    for key in ("home", "cache", "data"):
        folder = Path(p[key])
        reject_reparse_path(folder)
        folder.mkdir(parents=True, exist_ok=True)
    home = Path(p["home"])
    target = home / "victory-settings.txt"
    if target.exists():
        if target.is_symlink():
            raise ValueError("Settings no admite enlace")
        # One reversible local backup; no DATA file is changed.
        (home / "victory-settings.anterior.txt").write_bytes(target.read_bytes())
    body = "".join(f"{k}={v}\n" for k, v in sorted(p["settings"].items()))
    temporary = home / "victory-settings.preparando.txt"
    temporary.write_text(body, encoding="utf-8", newline="\n")
    temporary.replace(target)
    (home / "victory.toml").write_text("# Configuración vacía e independiente; opciones en argv/menu.\n", encoding="utf-8")


@contextlib.contextmanager
def state_lock(root: Path):
    import msvcrt
    assert_owned(root)
    root.mkdir(parents=True, exist_ok=True)
    # Mark before creating the lock, so a failed lock does not make the folder foreign.
    marker = root / "base10-state.json"
    if not marker.exists():
        marker.write_text(json.dumps({"schema_version": 1, "owner": "VIctory-Base10-Compartida"}), encoding="utf-8")
    with (root / "launch.lock").open("a+b") as f:
        if f.tell() == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise ValueError("Otro inicio/preparación de este paquete está abierto") from e
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def launch(p: dict, *, only_prepare=False) -> int:
    with state_lock(Path(p["root"])):
        game_name = Path(p["argv"][2]).name
        runtime_name = Path(p["argv"][0]).name
        if game_running(game_name, runtime_name):
            raise ValueError("Cierre VIctory/juego antes de preparar o cambiar perfil; no se detiene ningún proceso")
        prepare(p)
        if only_prepare:
            return 0
        print("Inicio manual. Los cambios F1 de este perfil se sustituyen por el preset en el próximo inicio.", flush=True)
        child = subprocess.Popen(p["argv"], env=p["env"], cwd=p["cwd"], shell=False)
        code = child.wait()
        # F1 can restart the parent after a delay. Keep the lock while any title/VIctory remains,
        # then require 12 quiet seconds. Exit code belongs to the first child only.
        quiet_since = None
        while True:
            if game_running(game_name, runtime_name):
                quiet_since = None
            elif quiet_since is None:
                quiet_since = time.monotonic()
            elif time.monotonic() - quiet_since >= 12:
                break
            time.sleep(1)
        return code


def verify_source(source: Path) -> dict:
    source = source.resolve()
    manifest = read_json(HERE / "fuente-base10.json")
    bad = []
    for relative, expected in manifest["source_files"].items():
        p = source / relative
        if not p.is_file() or hashlib.sha256(p.read_bytes().replace(b"\r", b"")).hexdigest() != expected:
            bad.append(relative)
    if bad:
        raise ValueError("Fuente no coincide con BASE10: " + ", ".join(bad[:15]))
    return {"source_files_verified": len(manifest["source_files"]), "upstream_commit": PIN}


def build_receipt(exe: Path, source: Path) -> None:
    checked = verify_source(source)
    result = {"schema_version": 1, **checked, "executable_sha256": digest(exe),
              "source_manifest_sha256": digest(HERE / "fuente-base10.json"),
              "patch_sha256": digest(HERE / "patches/0001-base10.patch"),
              "note": "Recibo local de compilación, no firma ni garantía de seguridad"}
    exe.with_name(exe.name + ".base10.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="BASE10 portable: plan por defecto; ningún juego al importar o comprobar")
    ap.add_argument("--action", choices=("plan", "prepare", "play", "verify-source", "receipt"), default="plan")
    ap.add_argument("--config", type=Path, default=HERE / "config.usuario.toml")
    for key in ("victory-exe", "game-exe", "game-dir", "streamline-dir", "state-root"):
        ap.add_argument("--" + key)
    ap.add_argument("--preset", choices=PRESETS)
    ap.add_argument("--rt-experimental", action="store_true", default=None)
    ap.add_argument("--source", type=Path)
    options = ap.parse_args(argv)
    if options.action in ("verify-source", "receipt"):
        if not options.source:
            ap.error("--source requerido")
        if options.action == "verify-source":
            print(json.dumps(verify_source(options.source), indent=2))
        else:
            build_receipt(absolute(options.victory_exe or "", "victory-exe", file=True), options.source)
        return 0
    config = {}
    if options.config.is_file():
        config = tomllib.loads(options.config.read_text(encoding="utf-8-sig"))
    elif options.config != HERE / "config.usuario.toml":
        raise ValueError("No existe la configuración elegida")
    for key in ("victory_exe", "game_exe", "game_dir", "streamline_dir", "state_root", "preset", "rt_experimental"):
        value = getattr(options, key)
        if value is not None:
            config[key] = value
    p = plan(config)
    if options.action == "plan":
        printable = {k: v for k, v in p.items() if k != "env"}
        print(json.dumps(printable, ensure_ascii=False, indent=2))
        return 0
    return launch(p, only_prepare=options.action == "prepare")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        raise SystemExit(2)
