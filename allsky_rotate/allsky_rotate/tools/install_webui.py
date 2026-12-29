#!/usr/bin/env python3
"""Install the manifest-covered Rotate Image WebUI bridge and User Guide."""
import hashlib
import os
import pwd
import re
import stat
from pathlib import Path
import secrets
import subprocess

HERE=Path(__file__).resolve().parent
ALLSKY=HERE.parents[6]
WEB=ALLSKY/"html/includes"
SRC=HERE/"rotator-calibration.php.in"
DST=WEB/"rotator-calibration.php"
STAGE=ALLSKY/".rotator-calibration-stage"
MARKER=b"// Rotate Image managed WebUI bridge, revision "
LEGACY_SHA="cc178a8899b8ecc1daca03c75de53152df973fda003e540f7803be54a1f6c56e"
if HERE.parent.name!="allsky_rotate" or HERE.parent.parent.name!="data" or not (WEB/"functions.php").is_file() or WEB.resolve()!=WEB:
    raise SystemExit("Cannot locate the Allsky WebUI for the Rotate Image archive helper.")
if SRC.is_symlink() or not SRC.is_file() or MARKER not in SRC.read_bytes()[:150]:
    raise SystemExit("Missing or invalid Rotate Image WebUI bridge.")
if DST.is_symlink() or (DST.exists() and not DST.is_file()):
    raise SystemExit("Refusing to overwrite an unexpected Rotate Image WebUI path.")
VAR_SRC=HERE/"rotator-variables.php.in"
VAR_DST=WEB/"rotator-variables.php"
VAR_MARKER='// Rotate Image managed Variables helper, revision 1'.encode("ascii")
VAR_LEGACY_SHA='69555f46b90fedaab36e5525ad584fcfc2132e0734eff9cc0fb92d2bb23536ee'
if VAR_SRC.is_symlink() or not VAR_SRC.is_file() or VAR_MARKER not in VAR_SRC.read_bytes()[:150]:
    raise SystemExit("Missing or invalid Rotate Image Variables helper.")
if VAR_DST.is_symlink() or (VAR_DST.exists() and not VAR_DST.is_file()):
    raise SystemExit("Refusing to overwrite an unexpected Rotate Image Variables path.")
if VAR_DST.is_file():
    existing=VAR_DST.read_bytes()
    if VAR_MARKER not in existing[:150] and hashlib.sha256(existing).hexdigest()!=VAR_LEGACY_SHA:
        raise SystemExit("An unmanaged Rotate Image Variables helper already exists.")
subprocess.run(["/usr/bin/php","-l",str(VAR_SRC)],check=True,capture_output=True)
DOC_DIR=ALLSKY/"html/docs/allsky_modules/extra"
DOC_SRC=HERE.parent/"docs/rotate_image.html"
DOC_DST=DOC_DIR/"rotate_image.html"
DOC_MARKER=b"<!-- Rotate Image managed User Guide -->"
DOC_LEGACY_SHA="b3c71a73591ef96d5377edc3f7dfab61a8ee49a7690d5942bd4ec1324ab40658"
if not DOC_DIR.is_dir() or DOC_DIR.resolve()!=DOC_DIR:
    raise SystemExit("Cannot locate the Allsky documentation directory.")
if DOC_SRC.is_symlink() or not DOC_SRC.is_file() or DOC_MARKER not in DOC_SRC.read_bytes()[:150]:
    raise SystemExit("Missing or invalid Rotate Image User Guide.")
if DOC_DST.is_symlink() or (DOC_DST.exists() and not DOC_DST.is_file()):
    raise SystemExit("Refusing to overwrite an unexpected Rotate Image User Guide path.")
if DOC_DST.is_file():
    existing=DOC_DST.read_bytes()
    if DOC_MARKER not in existing[:150] and hashlib.sha256(existing).hexdigest()!=DOC_LEGACY_SHA:
        # Keep an existing native or locally customised guide.
        DOC_DST=None
MEDIA_SRC=DOC_SRC.parent/"rotate-image-media"
MEDIA_DST=DOC_DIR/"rotate-image-media"
MEDIA_FILES=tuple(
    f"{name}-final.{extension}"
    for name in ("north-up", "circular-mask", "flow-settings")
    for extension in ("jpg", "mp4")
)
if DOC_DST is not None:
    if not MEDIA_SRC.is_dir() or MEDIA_SRC.is_symlink():
        raise SystemExit("Missing Rotate Image video guides.")
    if MEDIA_DST.is_symlink() or (MEDIA_DST.exists() and not MEDIA_DST.is_dir()):
        raise SystemExit("Refusing to overwrite an unexpected Rotate Image media path.")
    for name in MEDIA_FILES:
        source=MEDIA_SRC/name
        destination=MEDIA_DST/name
        if source.is_symlink() or not source.is_file() or source.stat().st_size==0:
            raise SystemExit(f"Missing Rotate Image guide asset: {name}")
        if destination.is_symlink() or (destination.exists() and not destination.is_file()):
            raise SystemExit(f"Unexpected Rotate Image guide asset path: {name}")
web_user=pwd.getpwnam("www-data")
if not STAGE.exists() and not STAGE.is_symlink():
    if os.geteuid()==0 or (os.geteuid()==web_user.pw_uid and os.access(ALLSKY,os.W_OK)):
        STAGE.mkdir(mode=0o700)
        if os.geteuid()==0:
            os.chown(STAGE,web_user.pw_uid,web_user.pw_gid)
    else:
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/mkdir","-m","0700",str(STAGE)],check=True)
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/chown","www-data:www-data",str(STAGE)],check=True)
info=STAGE.lstat()
if not stat.S_ISDIR(info.st_mode) or info.st_uid!=web_user.pw_uid or info.st_mode&0o077:
    raise SystemExit("The existing Rotate Image calibration history directory has unexpected permissions.")
if DST.is_file():
    existing=DST.read_bytes()
    if MARKER not in existing[:150] and hashlib.sha256(existing).hexdigest()!=LEGACY_SHA:
        raise SystemExit("An unmanaged calibration helper already exists. Back it up and remove it before installing.")
subprocess.run(["/usr/bin/php","-l",str(SRC)],check=True,capture_output=True)
def install_file(source, destination, payload=None):
    if payload is None:
        payload=source.read_bytes()
    if destination.is_file() and destination.read_bytes()==payload:
        return
    directory=destination.parent
    temp=directory/(".rotate-install-"+secrets.token_hex(12)+".tmp")
    try:
        if os.access(directory,os.W_OK):
            with temp.open("xb") as file:
                file.write(payload)
            temp.chmod(0o644)
            os.replace(temp,destination)
        else:
            # Write the verified bytes through a private local temporary directory.
            import tempfile
            with tempfile.TemporaryDirectory(prefix="rotate-install-") as work:
                pending=Path(work)/destination.name
                pending.write_bytes(payload)
                pending.chmod(0o644)
                subprocess.run(["/usr/bin/sudo","-n","/usr/bin/cp","--",str(pending),str(temp)],check=True)
            subprocess.run(["/usr/bin/sudo","-n","/usr/bin/mv","-T","--",str(temp),str(destination)],check=True)
    finally:
        if temp.exists():
            try: temp.unlink()
            except PermissionError:
                subprocess.run(["/usr/bin/sudo","-n","/usr/bin/rm","--",str(temp)],check=False,capture_output=True)
    if destination.read_bytes()!=payload:
        raise SystemExit(f"Rotate Image installation failed verification: {destination.name}")

# Preview files must be outside the remote Website directory.
PREVIEW_SRC=HERE/"rotator-preview.php.in"
PREVIEW_DST=WEB/"rotator-preview.php"
PREVIEW_MARKER=b"// Rotate Image managed preview endpoint."
if PREVIEW_SRC.is_symlink() or not PREVIEW_SRC.is_file() or PREVIEW_MARKER not in PREVIEW_SRC.read_bytes()[:150]:
    raise SystemExit("Missing or invalid Rotate Image preview helper.")
if PREVIEW_DST.is_symlink() or (PREVIEW_DST.exists() and not PREVIEW_DST.is_file()):
    raise SystemExit("Unexpected Rotate Image preview helper path.")
if PREVIEW_DST.is_file() and PREVIEW_MARKER not in PREVIEW_DST.read_bytes()[:150]:
    raise SystemExit("An unmanaged Rotate Image preview helper already exists.")
subprocess.run(["/usr/bin/php","-l",str(PREVIEW_SRC)],check=True,capture_output=True)

IMAGES=HERE.parent/"images"
if IMAGES.is_symlink() or (IMAGES.exists() and (not IMAGES.is_dir() or IMAGES.resolve()!=IMAGES)):
    raise SystemExit("Unexpected Rotate Image images path.")
# Use the standard module-data group, with setgid so created files inherit it.
group=HERE.parent.stat().st_gid
if not IMAGES.exists():
    if os.access(HERE.parent,os.W_OK):
        IMAGES.mkdir(mode=0o775)
    else:
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/mkdir","-m","0775",str(IMAGES)],check=True)
if IMAGES.stat().st_gid!=group:
    try:
        os.chown(IMAGES,-1,group)
    except PermissionError:
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/chgrp",str(group),str(IMAGES)],check=True)
if stat.S_IMODE(IMAGES.stat().st_mode)!=0o2775:
    try:
        IMAGES.chmod(0o2775)
    except PermissionError:
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/chmod","2775",str(IMAGES)],check=True)

install_file(PREVIEW_SRC,PREVIEW_DST)
# Do not leave dev.5's generated files or FTP-breaking symlinks in the Website.
legacy=ALLSKY/"html/allsky"
if legacy.is_dir() and not legacy.is_symlink() and legacy.resolve()==legacy:
    for name in ("rotation_geometry.json","rotation_preview.jpg",
                 "rotation_performance_day.json","rotation_performance_night.json"):
        old=legacy/name
        if old.is_symlink() or old.is_file():
            try:
                old.unlink()
            except PermissionError:
                subprocess.run(["/usr/bin/sudo","-n","/usr/bin/rm","--",str(old)],check=True)

install_file(SRC,DST)
install_file(VAR_SRC,VAR_DST)
if DOC_DST is not None:
    guide=DOC_SRC.read_bytes()
    # Use this Allsky release's bundled documentation assets when needed.
    sibling=DOC_DIR/"image_tuning.html"
    reference=sibling.read_bytes() if sibling.is_file() else b""
    for pattern in (
        rb"../../assets/javascripts/bundle\.[0-9a-f]+\.min\.js",
        rb"../../assets/javascripts/workers/search\.[0-9a-f]+\.min\.js",
        rb"../../assets/stylesheets/main\.[0-9a-f]+\.min\.css",
        rb"../../assets/stylesheets/palette\.[0-9a-f]+\.min\.css",
    ):
        current=re.search(pattern,guide)
        compatible=re.search(pattern,reference)
        if current and compatible and not (DOC_DIR/current[0].decode("ascii")).is_file():
            if (DOC_DIR/compatible[0].decode("ascii")).is_file():
                guide=guide.replace(current[0],compatible[0])
    if not MEDIA_DST.is_dir():
        if os.access(DOC_DIR,os.W_OK):
            MEDIA_DST.mkdir(mode=0o755)
        else:
            subprocess.run(["/usr/bin/sudo","-n","/usr/bin/mkdir","-m","0755",str(MEDIA_DST)],check=True)
    for name in MEDIA_FILES:
        install_file(MEDIA_SRC/name,MEDIA_DST/name)
    install_file(DOC_SRC,DOC_DST,guide)
    print("Installed Rotate Image User Guide.")
else:
    print("Preserved existing Rotate Image User Guide.")
print("Installed Rotate Image archive and calibration bridge.")
