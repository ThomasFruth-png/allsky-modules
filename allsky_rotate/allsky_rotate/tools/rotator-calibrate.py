#!/usr/bin/env python3
"""Private, bounded bridge from Allsky's authenticated WebUI to Ben's solver."""
import base64, fcntl, hashlib, json, math, os, re, secrets, shutil
import stat, subprocess, sys, tempfile, time
from pathlib import Path
from datetime import datetime, timedelta

NAME = re.compile(r"([A-Za-z0-9][A-Za-z0-9_. -]{0,47})[.](jpe?g|png)", re.IGNORECASE | re.ASCII)
HEX = re.compile(r"[0-9a-f]{48}")
TTL = 900
class Rejected(Exception): pass

def bounded_json(path, limit=65536):
    with path.open("rb") as f: data=f.read(limit+1)
    if len(data)>limit: raise Rejected("Invalid data size.")
    return json.loads(data)

def version(path):
    if path.is_symlink(): raise Rejected("A linked calibration file cannot be replaced.")
    if not path.exists(): return None
    with path.open("rb") as f: data=f.read(65537)
    if len(data)>65536: raise Rejected("Current calibration is too large.")
    return hashlib.sha256(data).hexdigest()

def validate(data, size):
    if not isinstance(data, dict): raise Rejected("Invalid solver output.")
    keys=("cx","cy","rot_deg","flip","W","H","rms_px","rms_deg","n_stars","a1","a3")
    for k in keys:
        v=data.get(k)
        if type(v) not in (int,float) or not math.isfinite(v): raise Rejected("Incomplete solver output.")
    if (data["W"],data["H"])!=size: raise Rejected("The input frame does not match the live camera resolution.")
    if (not 0<=data["cx"]<=size[0]-1 or not 0<=data["cy"]<=size[1]-1 or data["flip"] not in (-1,1)
        or data["n_stars"]<6 or data["rms_px"]<0 or data["rms_deg"]<0):
        raise Rejected("The solver result did not pass validation.")
    return {k:data[k] for k in keys}

def active_size(home):
    try:
        g=bounded_json(home/"tmp/rotate-image/rotation_geometry.json")
        w,h=g["width"],g["height"]
        if type(w) is int and type(h) is int and 0<w<=15000 and 0<h<=15000: return w,h
    except (OSError,ValueError,TypeError,KeyError): pass
    raise Rejected("Open a working Rotate Image preview before calibrating.")

def archive_pattern(home, custom=""):
    if custom:
        term = custom.strip()
        named = NAME.fullmatch(term)
        needle, ext = named.groups() if named else (term, None)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{1,47}", needle) or ".." in needle:
            raise Rejected("Enter at least two characters from the filename, without a folder.")
        # Literal substring within the bounded filename stem, never a path or a glob.
        suffix = re.escape(ext.lower()) if ext else r"(?:jpe?g|png)"
        pattern = re.compile(r"([0-9]{8})/(?=[A-Za-z0-9][A-Za-z0-9_. -]{0,47}-[0-9]{14}[.])"
                             r"[A-Za-z0-9_. -]*"+re.escape(needle)+r"[A-Za-z0-9_. -]*-([0-9]{14})[.]"+suffix,
                             re.IGNORECASE | re.ASCII)
        return pattern, term
    configured = None
    if not custom:
        try:
            configured = bounded_json(home/"config/settings.json", 1024*1024).get("filename", "image.jpg")
        except (FileNotFoundError, AttributeError):
            configured = "image.jpg"
    match = NAME.fullmatch(configured) if isinstance(configured, str) else None
    if not match:
        raise Rejected("Enter a base filename such as sky.jpg or sky.png." if custom else
                       "The current Allsky filename is not supported. Choose a JPEG or PNG filename under Advanced.")
    stem, ext = match.groups()
    if ".." in stem:
        raise Rejected("Enter a base filename, not a path.")
    pattern = re.compile(r"([0-9]{8})/"+re.escape(stem)+r"-([0-9]{14})(?i:[.]"+ext.lower()+r")")
    return pattern, stem+"-"+ "YYYYMMDDHHMMSS."+ext.lower()

def valid_archive_key(frame, pattern):
    match=pattern.fullmatch(frame)
    if not match:
        return False
    folder, stamp=match.groups()
    try:
        night=datetime.strptime(folder,"%Y%m%d").date()
        exposure=datetime.strptime(stamp,"%Y%m%d%H%M%S").date()
    except ValueError:
        return False
    # Allsky keeps the same nightly folder when captures cross midnight.
    return (exposure-night).days in (0,1)

def resolve_frame(images, frame, pattern):
    if not valid_archive_key(frame, pattern): raise Rejected("Select a valid archive frame.")
    try:
        candidate=images/frame
        if candidate.is_symlink() or candidate.parent.is_symlink(): raise OSError()
        p=candidate.resolve(strict=True)
        if not p.is_relative_to(images) or not p.is_file(): raise OSError()
        if not 512<=p.stat().st_size<=32*1024*1024: raise OSError()
        with p.open("rb") as f:
            header=f.read(8)
            if p.suffix.lower()==".png":
                if header!=b"\x89PNG\r\n\x1a\n": raise OSError()
            elif not header.startswith(b"\xff\xd8"): raise OSError()
        return p
    except OSError: raise Rejected("The selected photo no longer exists or is invalid.") from None

def atomic_write(dst, data):
    fd, filename=tempfile.mkstemp(prefix=".rotator-cal-",dir=dst.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            os.fchmod(f.fileno(),0o644)
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(filename,dst)
    finally:
        Path(filename).unlink(missing_ok=True)

def history_entry(path, identifier, current=False):
    if path.is_symlink() or not path.is_file(): return None
    try:
        data=bounded_json(path)
        w,h=data.get("W"),data.get("H")
        if type(w) is not int or type(h) is not int or not (0<w<=15000 and 0<h<=15000): return None
        metrics=validate(data,(w,h))
        stamp=data.get("frame_utc")
        try: photo_day=datetime.strptime(stamp,"%Y-%m-%d %H:%M:%S").isoformat()+"Z"
        except (ValueError,TypeError): photo_day=None
        return {"id":identifier,"current":current,"frame_utc":photo_day,
                "saved_at":int(path.stat().st_mtime),"metrics":metrics}
    except (OSError,ValueError,TypeError,AttributeError,Rejected): return None

def backup_paths(stage):
    paths=[]
    for p in stage.glob("rollback-*.json"):
        if re.fullmatch(r"rollback-[0-9a-f]{48}[.]json",p.name) and not p.is_symlink() and p.is_file():
            paths.append((p.stat().st_mtime,p))
    return (p for _,p in sorted(paths,reverse=True))

def backup_calibration_once(stage,target,ticket):
    revision=version(target)
    if revision is None:
        return
    for p in backup_paths(stage):
        try:
            if version(p)==revision:
                return
        except (OSError,Rejected):
            continue
    atomic_write(stage/("rollback-"+ticket+".json"),target.read_bytes())

def calibration_history(stage,target):
    current=history_entry(target,"current",True)
    revision=version(target)
    seen={revision} if current else set()
    entries=[]
    for p in backup_paths(stage):
        try: key=version(p)
        except (OSError,Rejected): continue
        if key is None or key in seen: continue
        entry=history_entry(p,p.stem[9:])
        if entry:
            entries.append(entry)
            seen.add(key)
            if len(entries)>=100: break
    return {"entries":([current] if current else [])+entries,"revision":revision or "missing"}

def restore_calibration(home,stage,target,revision,ticket,confirmed):
    if not confirmed or not HEX.fullmatch(ticket):
        raise Rejected("Select a saved calibration and confirm the restore.")
    if not secrets.compare_digest(version(target) or "missing",revision):
        raise Rejected("The active calibration changed. Reload the history before restoring.")
    snapshot=stage/("rollback-"+ticket+".json")
    if snapshot.is_symlink() or not snapshot.is_file():
        raise Rejected("The selected backup no longer exists.")
    with snapshot.open("rb") as f: content=f.read(65537)
    if len(content)>65536: raise Rejected("The saved calibration is invalid.")
    metrics=validate(json.loads(content),active_size(home))
    if not target.is_file() or target.read_bytes()!=content:
        backup_calibration_once(stage,target,secrets.token_hex(24))
        atomic_write(target,content)
    return {"metrics":metrics,**calibration_history(stage,target)}

def delete_calibration_backup(stage,target,revision,ticket,confirmed):
    if not confirmed or not HEX.fullmatch(ticket):
        raise Rejected("Select a calibration backup and confirm deletion.")
    if not secrets.compare_digest(version(target) or "missing",revision):
        raise Rejected("The active calibration changed. Reload the history before deleting.")
    # Only IDs currently shown as backups are eligible; never touch calibration.json.
    history=calibration_history(stage,target)
    if not any(item["id"]==ticket and not item["current"] for item in history["entries"]):
        raise Rejected("The selected backup is no longer available.")
    snapshot=stage/("rollback-"+ticket+".json")
    if snapshot.is_symlink() or not snapshot.is_file():
        raise Rejected("The selected backup no longer exists.")
    snapshot.unlink()
    return calibration_history(stage,target)

def archive_photo(folder, entry, pattern):
    key=folder+"/"+entry.name
    match=pattern.fullmatch(key)
    if not match or not valid_archive_key(key, pattern):
        return None
    try:
        info=entry.stat(follow_symlinks=False)
    except OSError:
        return None
    if stat.S_ISREG(info.st_mode) and 512<=info.st_size<=32*1024*1024:
        return key, match.group(2)
    return None

def archive_selection(images, selector, pattern):
    match=re.fullmatch(r"([0-9]{8})(?:/([0-9]{10}))?", selector) if selector else None
    if selector and match is None:
        raise Rejected("Select a valid capture date and hour.")
    date,hour=match.groups() if match else ("",None)
    if hour and hour[:8]!=date:
        raise Rejected("Select an hour on the selected capture date.")

    # A capture date can span two physical Allsky archive folders.
    folders={}
    for path in images.iterdir():
        if not re.fullmatch(r"[0-9]{8}",path.name) or path.is_symlink() or not path.is_dir():
            continue
        try:
            folder_date=datetime.strptime(path.name,"%Y%m%d")
            following=(folder_date+timedelta(days=1)).strftime("%Y%m%d")
        except (ValueError,OverflowError):
            continue
        missing={path.name,following}
        try:
            with os.scandir(path) as entries:
                for entry in entries:
                    match=pattern.fullmatch(path.name+"/"+entry.name)
                    if not match or match[2][:8] not in missing:
                        continue
                    captured=match[2][:8]
                    if archive_photo(path.name,entry,pattern):
                        folders.setdefault(captured,[]).append(path)
                        missing.remove(captured)
                        if not missing:
                            break
        except (FileNotFoundError,NotADirectoryError):
            continue
    days=sorted(folders,reverse=True)
    date=date or (days[0] if days else "")
    if selector and date not in folders:
        raise Rejected("This capture date is no longer available.")
    groups={}
    for folder in folders.get(date,[]):
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    match=pattern.fullmatch(folder.name+"/"+entry.name)
                    if not match or match[2][:8]!=date:
                        continue
                    item=archive_photo(folder.name,entry,pattern)
                    if item:
                        key, stamp=item
                        groups.setdefault(stamp[:10],[]).append(key)
        except (FileNotFoundError,NotADirectoryError):
            continue
    hours=sorted(groups,reverse=True)
    picked=hour or (hours[0] if hours else "")
    frames=sorted(groups.get(picked,[]),
                  key=lambda key:(pattern.fullmatch(key)[2], key),reverse=True)
    return dict(days=days,day=date,hours=hours,hour=picked,frames=frames)

def source_preview(source):
    from io import BytesIO
    from PIL import Image, ImageOps
    try:
        with Image.open(source, formats=("JPEG","PNG")) as image:
            if image.width*image.height>48_000_000:
                raise Rejected("This photo is too large to preview.")
            image.draft("RGB",(1100,1100))
            image=ImageOps.exif_transpose(image)
            image.thumbnail((1100,1100),Image.Resampling.LANCZOS)
            with BytesIO() as data:
                image.convert("RGB").save(data,format="JPEG",quality=90)
                return "data:image/jpeg;base64,"+base64.b64encode(data.getvalue()).decode("ascii")
    except (OSError,ValueError,Image.DecompressionBombError):
        raise Rejected("The selected photo could not be previewed.") from None

def execute(home, images, session, action, frame, ticket, confirmed, modules=None, custom="", upload=""):
    modules=modules or home/"config/myFiles/modules"
    target=modules/"calibration.json"
    stage=home/".rotator-calibration-stage"
    tool=modules/"moduledata/data/allsky_meteordetect/tools/calibrate_fisheye.py"
    python=home/"venv/bin/python"
    solver=tool.is_file() and os.access(python,os.X_OK)
    if action in ("list","preview","solve") and not upload:
        images=images.resolve(strict=True)
        pattern, label=archive_pattern(home,custom)
    if action=="list":
        return {**archive_selection(images,frame,pattern),"pattern":label,"solver_available":solver,"demo":False}
    if action=="preview":
        return {"preview":source_preview(resolve_frame(images,frame,pattern))}
    if not re.fullmatch(r"[a-f0-9]{64}",session): raise Rejected("Invalid web session.")
    if action=="solve" and not solver:
        raise Rejected("Ben's calibration tool is missing. Install a compatible Meteor Detection (temporal) package.")
    if action=="history" and not stage.exists() and not stage.is_symlink():
        return calibration_history(stage,target)
    if action=="solve":
        stage.mkdir(mode=0o700,exist_ok=True)
    st=stage.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.geteuid() or st.st_mode&0o077:
        raise Rejected("The private calibration staging folder is unavailable.")
    if action in ("history","restore","delete-backup"):
        with (stage/"lock").open("a") as lock:
            try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: raise Rejected("A calibration is running. Please wait.") from None
            if action=="history": return calibration_history(stage,target)
            if action=="delete-backup": return delete_calibration_backup(stage,target,frame,ticket,confirmed)
            return restore_calibration(home,stage,target,frame,ticket,confirmed)
    with (stage/"lock").open("a") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise Rejected("A calibration is running. Please wait.") from None
        now=time.time()
        for p in stage.iterdir():
            if p.is_dir() and not p.is_symlink() and HEX.fullmatch(p.name) and now-p.stat().st_mtime>TTL:
                shutil.rmtree(p)
        if action=="solve":
            if not confirmed: raise Rejected("Confirm that the frame was not rotated, masked or overlaid.")
            size=active_size(home)
            if upload:
                try:
                    if not re.fullmatch(r"[0-9]{14}",frame): raise ValueError()
                    stamp=datetime.strptime(frame,"%Y%m%d%H%M%S")
                    if stamp.year<1970: raise ValueError()
                except ValueError:
                    raise Rejected("Enter the original capture date and local time.") from None
                source=Path(upload)
                with source.open("rb") as f: header=f.read(8)
                if header==b"\x89PNG\r\n\x1a\n": ext="png"
                elif header.startswith(b"\xff\xd8"): ext="jpg"
                else: raise Rejected("Choose a valid JPEG or PNG photo.")
                if not 512<=source.stat().st_size<=16*1024*1024: raise Rejected("Invalid photo size.")
                source_name=f"upload-{frame}.{ext}"
            else:
                source=resolve_frame(images,frame,pattern)
                source_name=source.name
            from PIL import Image
            try:
                with Image.open(source, formats=("JPEG","PNG")) as photo:
                    if photo.size!=size: raise Rejected("The input frame does not match the live camera resolution.")
            except (OSError,ValueError,Image.DecompressionBombError):
                raise Rejected("The selected photo cannot be decoded.") from None
            token=secrets.token_hex(24)
            task=stage/token;task.mkdir(mode=0o700)
            try:
                original=version(target)
                local=task/source_name
                shutil.copyfile(source,local)
                work=task/"calibration.json";preview=task/"check.jpg"
                args=[str(python),str(tool),str(local),"--out",str(work),"--preview",str(preview)]
                try:
                    subprocess.run(args,cwd=tool.parent,env={**os.environ,"ALLSKY_HOME":str(home)},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=40,check=True)
                except subprocess.TimeoutExpired: raise Rejected("The solver timed out. Try a clearer frame.") from None
                except subprocess.CalledProcessError: raise Rejected("No reliable solution. Try a clearer frame with visible stars.") from None
                if not work.is_file() or not preview.is_file(): raise Rejected("The solver did not return a result.")
                metrics=validate(bounded_json(work),size)
                with preview.open("rb") as f: photo=f.read(4*1024*1024+1)
                if not photo.startswith(b"\xff\xd8") or len(photo)>4*1024*1024: raise Rejected("The control image is invalid or too large.")
                (task/"meta.json").write_text(json.dumps({"session":session,"previous":original,"at":now}))
                local.unlink()
                return {"ticket":token,"metrics":metrics,"preview":"data:image/jpeg;base64,"+base64.b64encode(photo).decode("ascii")}
            except BaseException:
                shutil.rmtree(task)
                raise
        if action!="apply" or not HEX.fullmatch(ticket): raise Rejected("No valid pending calibration.")
        task=stage/ticket
        if not task.is_dir() or task.is_symlink(): raise Rejected("Calibration expired. Run it again.")
        meta=bounded_json(task/"meta.json")
        if meta["session"]!=session or now-meta["at"]>TTL: raise Rejected("Calibration expired. Run it again.")
        work=task/"calibration.json"
        metrics=validate(bounded_json(work),active_size(home))
        if version(target)!=meta["previous"]: raise Rejected("The current calibration has changed. Run a fresh calibration.")
        content=work.read_bytes()
        if not target.is_file() or target.read_bytes()!=content:
            backup_calibration_once(stage,target,ticket)
            atomic_write(target,content)
        shutil.rmtree(task)
        return {"metrics":metrics}

if __name__=="__main__":
    os.umask(0o077)
    try:
        _,home,images,session,action,frame,ticket,confirmed,modules,*custom=sys.argv
        data=execute(Path(home).resolve(strict=True),Path(images),session,action,frame,ticket,confirmed=="yes",Path(modules).resolve(strict=True),custom[0] if custom else "",custom[1] if len(custom)>1 else "")
        print(json.dumps({"ok":True,**data},allow_nan=False))
    except Rejected as e: print(json.dumps({"ok":False,"error":str(e)}))
    except (OSError,ValueError,KeyError,TypeError,OverflowError):
        print(json.dumps({"ok":False,"error":"The calibration could not be completed. Check the Allsky installation and file permissions."}))
