"""Allsky Image Studio v0.3.5."""
from functools import lru_cache
import math
import json
import struct
import zlib
import os
from pathlib import Path
import tempfile
import time
import fcntl
try:
    import cv2
except ImportError:
    cv2 = None
import numpy as np
import allsky_shared
from allsky_base import ALLSKYMODULEBASE


def number(settings, key, default, low, high):
    try:
        n = float(settings.get(key, default))
        return min(high, max(low, n)) if math.isfinite(n) else default
    except (ValueError, TypeError):
        return default

@lru_cache(maxsize=24)
def curve(bits, ev, black, white, method, strength, wb):
    maxval = (1 << bits) - 1
    x = np.arange(maxval + 1, dtype=np.float64) / maxval
    x = np.clip((x * (2**ev) * wb - black) / (white-black), 0, 1)
    if method == 'Asinh':
        x = np.arcsinh(strength*x) / np.arcsinh(strength)
    elif method == 'Gamma':
        x = x ** (1 / strength)
    elif method == 'Log':
        x = np.log1p(strength*x) / np.log1p(strength)
    elif method == 'Midtones':
        m = 1 / (1 + strength)
        x = (1-m)*x / (m + (1-2*m)*x)
    return np.floor(x * maxval + 0.5).astype(np.uint8 if bits == 8 else np.uint16)

def process(image, settings):
    if image is None or image.dtype not in (np.uint8, np.uint16):
        raise ValueError('Expected an 8- or 16-bit image')
    if image.ndim != 2 and (image.ndim != 3 or image.shape[2] not in (1, 3)):
        raise ValueError('Expected monochrome or BGR')
    ev = number(settings,'ev',0,-4,4)
    black = number(settings,'black',0,0,.98)
    white = max(black+.001, number(settings,'white',1,.001,1))
    strength = number(settings,'strength',3,.1,30)
    method = str(settings.get('stretch','Linear'))
    bits = image.dtype.itemsize * 8
    gains = tuple(number(settings,k,1,.25,4) for k in ('blue','green','red')) if image.ndim == 3 and image.shape[2] == 3 else (1,)
    if ev == black == 0 and white == 1 and method == 'Linear' and all(v == 1 for v in gains):
        return image
    tables = [curve(bits,ev,black,white,method,strength,v) for v in gains]
    if cv2 is not None and bits == 8 and all(g == gains[0] for g in gains):
        out = cv2.LUT(image, tables[0])
        return out.reshape(image.shape)
    out = np.empty_like(image)
    if len(tables) == 1:
        if cv2 is not None and bits == 8:
            out[:] = cv2.LUT(image,tables[0]).reshape(image.shape)
        else:
            for start in range(0,image.shape[0],128):
                out[start:start+128] = tables[0][image[start:start+128]]
    else:
        for i, t in enumerate(tables):
            if cv2 is not None and bits == 8:
                out[:,:,i] = cv2.LUT(image[:,:,i],t)
            else:
                for start in range(0,image.shape[0],128):
                    out[start:start+128,:,i] = t[image[start:start+128,:,i]]
    return out

def detail_filter(image, amount, sharpen=False):
    """Conservative per-frame detail adjustment, on Mono or BGR (8/16 bit)."""
    if not amount or cv2 is None:
        return image
    if image is None or image.dtype not in (np.uint8, np.uint16):
        raise ValueError('Expected an 8- or 16-bit image')
    if image.ndim != 2 and (image.ndim != 3 or image.shape[2] not in (1, 3)):
        raise ValueError('Expected monochrome or BGR')
    factor = np.iinfo(image.dtype).max / 255.
    blurred = cv2.GaussianBlur(image, (3, 3), 0, borderType=cv2.BORDER_REPLICATE).reshape(image.shape)
    out = np.empty_like(image)
    # Bound floating point temporaries on full-resolution color captures.
    for y in range(0, image.shape[0], 128):
        orig = image[y:y+128]
        residual = orig.astype(np.float32) - blurred[y:y+128]
        color = orig.ndim == 3
        peak = np.max(np.abs(residual), axis=2, keepdims=True) if color else np.abs(residual)
        light = orig.max(axis=2, keepdims=True) if color else orig
        if sharpen:
            weight = np.clip((peak - 3 * factor) / (3 * factor), 0, 1)
            change = np.clip(residual * weight * (.35 * amount / 100), -5 * factor, 5 * factor)
        else:
            weight = np.clip(1 - (peak / (12 * factor))**2, 0, 1)
            change = residual * weight * (-.65 * amount / 100)
        change = np.where((light <= 2 * factor) | (light == 255 * factor), 0, change)
        out[y:y+128] = np.floor(np.clip(orig + change, 0, 255 * factor) + .5)
    return out


PARAM_DEFAULTS = {
    'apply':'false','stretch':'Linear','ev':'0','black':'0','white':'1',
    'strength':'3','red':'1','green':'1','blue':'1','denoise':'0','sharpen':'0'
}

def is_on(value):
    return str(value).strip().lower() in ('true','1','yes','on','checked')

def capture_phase(event):
    phase = str(event).strip().lower()
    if phase in ('day','night'):
        return phase
    for key in ('AS_DAY_OR_NIGHT','DAY_OR_NIGHT'):
        phase = os.environ.get(key,'').strip().lower()
        if phase in ('day','night'):
            return phase
    return None

def write_preview(image, current, phase, seconds=12, metadata=None):
    """Export a bounded, pre-curve snapshot without modifying the flow image."""
    if cv2 is None or phase not in ('day','night'):
        return False
    if image.dtype not in (np.uint8,np.uint16):
        return False
    if image.ndim not in (2,3) or (image.ndim==3 and image.shape[2] not in (1,3)):
        return False
    if not current.is_dir():
        raise ValueError('Allsky current_images directory not found')
    dst = current / f'image-studio-{phase}.png'
    lock = current / f'.image-studio-{phase}.lock'
    with lock.open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            age = time.time() - dst.stat().st_mtime
            if 0 <= age < seconds:
                return False
        except FileNotFoundError:
            pass
        h,w = image.shape[:2]
        ratio = min(1,900/w,600/h)
        small = cv2.resize(image,(max(1,round(w*ratio)),max(1,round(h*ratio))),interpolation=cv2.INTER_AREA) if ratio < 1 else image
        if small.dtype == np.uint16:
            small = (small >> 8).astype(np.uint8)
        ok,png = cv2.imencode('.png',small,[cv2.IMWRITE_PNG_COMPRESSION,1])
        if not ok:
            return False
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=current,prefix='.image-studio-',suffix='.tmp',delete=False) as handle:
                tmp = Path(handle.name)
                handle.write(png_metadata(png.tobytes(),metadata))
                os.fchmod(handle.fileno(),0o644)
            os.replace(tmp,dst)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        return True


AUTO_KEYS=('ev','black','white','strength','red','green','blue')

def auto_step(image, phase, previous=None):
    """Estimate a restrained output profile; no camera control or image mutation."""
    days=phase=='day'
    previous=previous or {}
    defaults={'ev':0.0,'black':0.0,'white':1.0,'strength':.55 if days else 2.5,'red':1.0,'green':1.0,'blue':1.0}
    limits={'ev':(-.65,.85),'black':(0,.075),'white':(.64,1),'strength':(.1,4.0),
            'red':(.82,1.22),'green':(1.,1.),'blue':(.82,1.22)}
    starting={k:number(previous.get('profile',{}),k,defaults[k],*limits[k]) for k in AUTO_KEYS}
    # Avoid an always-on aggressive change on the first frame or a missing measurement.
    prior_stretch=previous.get('profile',{}).get('stretch','Linear')
    profile={**starting,'stretch':prior_stretch if prior_stretch in ('Linear','Asinh') else 'Linear'}
    state={'profile':profile,'reference':number(previous,'reference',0.,0.,1.),
           'pending':int(number(previous,'pending',0,-2,2))}
    if image is None or image.dtype not in (np.uint8,np.uint16) or image.ndim not in (2,3) or min(image.shape[:2])<4:
        return profile,state,'no usable image'
    if image.ndim==3 and image.shape[2] not in (1,3):
        return profile,state,'unsupported channels'
    h,w=image.shape[:2]
    stride=max(1,math.ceil(math.sqrt(h*w/36000)))
    rows=np.arange(stride//2,h,stride)
    cols=np.arange(stride//2,w,stride)
    # Restrict statistics to the central sky rather than rotator padding/horizon.
    roi=((rows[:,None]+.5-h/2)/(.43*h))**2+((cols[None,:]+.5-w/2)/(.43*w))**2<=1
    maxv=np.iinfo(image.dtype).max
    samples=image[rows[:,None],cols[None,:]][roi].astype(np.float32)/maxv
    if not samples.size:
        return profile,state,'empty sky sample'
    color=image.ndim==3 and image.shape[2]==3 and bool(np.any(np.ptp(samples,axis=1)>2/maxv))
    if not color:
        for k in ('red','green','blue'): starting[k]=profile[k]=1.
    if color:
        luminance=samples @ np.array([.0722,.7152,.2126],dtype=np.float32)
        bright=samples.max(axis=1)
    else:
        luminance=samples.reshape(-1) if samples.ndim==1 or samples.shape[-1]==1 else samples[:,1]
        bright=luminance
    valid=(bright>2/maxv)&(bright<.975)
    sky=luminance[valid]
    if sky.size<max(10,.2*luminance.size):
        return profile,state,'held: mostly black or saturated'
    q10,mid,q90,q995=np.quantile(sky,[.10,.50,.90,.995])
    if not (.006<=mid<=.9) or q90-q10<.004:
        return profile,state,'held: weak or clipped sky sample'
    ref=state['reference']
    delta=(mid+.004)/(ref+.004)
    if ref and (delta>2.8 or delta<1/2.8):
        sign=1 if delta>1 else -1
        pending=state['pending']
        hits=abs(pending)+1 if sign*pending>0 else 1
        if hits<3:
            state['pending']=sign*hits
            return profile,state,'held: abrupt brightness change'
        state['reference']=float(mid)
    else:
        state['reference']=float(mid if not ref else .88*ref+.12*mid)
    state['pending']=0
    target=.27 if days else .065
    wanted={
        'ev':float(np.clip(math.log2(target/mid),-.6 if days else -.5,.65 if days else .85)),
        'black':float(np.clip(q10*(.24 if days else .34),0,.05)),
        'white':float(np.clip(q995*1.12+.05,.78 if days else .64,1)),
        'strength':float(np.clip(.33/max(.15,q90-q10),.28,1.3)) if days else float(np.clip(.17/(mid+.035),1.6,4.0)),
        'red':1.0,'green':1.0,'blue':1.0
    }
    if color:
        use=valid&(luminance>=q10)&(luminance<=q90)
        if use.sum()>=12:
            blue,green,red=np.median(samples[use],axis=0)
            if min(blue,green,red)>.008:
                balance=.48 if days else .24
                lo,hi=(.82,1.22) if days else (.90,1.12)
                for key,value in [('red',red),('blue',blue)]:
                    wanted[key]=float(np.clip((green/value)**balance,lo,hi))
    weight=.14 if days else .075
    pace={'ev':.08,'black':.002,'white':.017,'strength':.075,'red':.012,'green':0,'blue':.012}
    for k in AUTO_KEYS:
        profile[k]=float(starting[k]+np.clip(weight*(wanted[k]-starting[k]),-pace[k],pace[k]))
    profile['stretch']='Asinh'
    state['profile']=profile
    return profile,state,'tracking' if color else 'tracking (mono)'

@lru_cache(maxsize=8)
def contrast_roi(h, w):
    y,x=np.ogrid[:h,:w]
    return ((y+.5-h/2)/(.32*h))**2+((x+.5-w/2)/(.32*w))**2<=1

def contrast_signals(image):
    """Bound the work and measure compact structure inside the central sky."""
    if cv2 is None or min(image.shape[:2])<96:
        return None
    h,w=image.shape[:2]
    scale=min(1.,420/max(h,w))
    thumb=cv2.resize(image,(max(1,round(w*scale)),max(1,round(h*scale))),
                     interpolation=cv2.INTER_AREA) if scale<1. else image
    if min(thumb.shape[:2])<64:
        return None
    grey=(cv2.cvtColor(thumb,cv2.COLOR_BGR2GRAY) if thumb.ndim==3 and thumb.shape[2]==3
          else thumb.reshape(thumb.shape[:2]))
    luma=grey.astype(np.float32)/np.iinfo(grey.dtype).max
    roi=contrast_roi(*luma.shape)
    core=luma[roi]
    if np.count_nonzero((core>.006)&(core<.94))<.8*core.size:
        return None
    lo,mid,hi=np.quantile(core,[.1,.5,.9])
    hp=luma-cv2.GaussianBlur(luma,(7,7),1.35)
    center=hp[roi]
    mad=float(np.median(np.abs(center-np.median(center))))
    threshold=max(.005,6*mad,.045*float(mid))
    peaks=(hp>threshold)&(hp>=cv2.dilate(hp,np.ones((3,3),np.uint8)))&roi&(luma<.985)
    return float(mid),float(hi-lo),int(np.count_nonzero(peaks))

def contrast_guard(image, base, state, previous, status):
    """Stay neutral by default; limit only tone lift, never rotate/mask/color the image."""
    old=previous.get('contrast_guard',{})
    if not isinstance(old,dict):
        old={}
    ref=old.get('reference',{})
    if not isinstance(ref,dict):
        ref={}
    dim=number(old,'blend',0,0,1)
    bad=int(number(old,'bad',0,0,4))
    good=int(number(old,'good',0,0,5))
    active=is_on(old.get('active',False))
    if status.startswith('tracking') or status=='held: abrupt brightness change':
        signals=contrast_signals(image)
    else:
        signals=None
    label='watching for a clear reference'
    if signals is not None:
        mid,span,peaks=signals
        ref_mid=number(ref,'mid',0,0,1)
        ref_span=number(ref,'span',0,0,1)
        ref_peaks=number(ref,'peaks',0,0,100000)
        if ref_peaks<12:
            if peaks>=18:
                ref={'mid':mid,'span':span,'peaks':peaks}
        else:
            star_loss=peaks<.48*ref_peaks
            low_contrast=span<.70*max(ref_span,.010)
            bright=mid>max(ref_mid*1.14,ref_mid+.012)
            suspect=star_loss and (low_contrast or bright)
            recovered=peaks>=.72*ref_peaks
            if suspect:
                bad=min(4,bad+1)
                good=0
                active=active or bad==4
            elif recovered:
                good=min(5,good+1)
                bad=0
                if good==5:
                    active=False
                if not active and not bright:
                    alpha=.035
                    ref={k:(1-alpha)*v+alpha*n for k,v,n in (
                        ('mid',ref_mid,mid),('span',ref_span,span),('peaks',ref_peaks,peaks))}
            else:
                bad=good=0
            label='clear reference ready'
    # Unknown frames neither train the reference nor trigger/release protection.
    if signals is None:
        bad=good=0
    elif active:
        dim=min(1.,dim+.20)
    elif good>=5 or dim>0:
        dim=max(0.,dim-.125)
    state['contrast_guard']={'reference':ref,'blend':dim,'bad':bad,'good':good,'active':active}
    if not dim:
        return base,label
    out=dict(base)
    # Pull Asinh toward a mild curve and suppress digital brightening only.
    out['ev']-=dim*max(0.,out['ev'])
    if out.get('stretch')=='Asinh':
        out['strength']-=dim*max(0.,out['strength']-1.10)
    return out,('low contrast · stretch limited' if active else 'recovering · easing toward normal')


def capture_data():
    values={}
    for field, names in {'exp_us':('AS_EXPOSURE_US','EXPOSURE_US'),'gain':('AS_GAIN','GAIN')}.items():
        for name in names:
            try: value=float(os.environ.get(name,''))
            except (TypeError,ValueError): continue
            if math.isfinite(value) and value>=0:
                values[field]=value
                break
    return values

def automatic_profile(image, phase, directory, debug=False, protect=False, timings=None):
    if debug:
        profile,_,status=auto_step(image,phase)
        return profile,status
    lock=directory/f'.image-studio-auto-{phase}.lock'
    path=directory/f'.image-studio-auto-{phase}.json'
    with lock.open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prev={}
        try:
            if time.time()-path.stat().st_mtime<1800 and path.stat().st_size<8192:
                prev=json.loads(path.read_text())
                if not isinstance(prev,dict) or not isinstance(prev.get('profile'),dict):prev={}
        except (FileNotFoundError,ValueError):
            pass
        profile,new_state,status=auto_step(image,phase,prev)
        if protect and phase=='night':
            started=time.perf_counter()
            profile,label=contrast_guard(image,profile,new_state,prev,status)
            if timings is not None:
                timings['guard_ms']=round((time.perf_counter()-started)*1000,2)
            status += ' | '+label
        if new_state!=prev:
            tmp=None
            try:
                with tempfile.NamedTemporaryFile(dir=directory,mode='w',prefix='.image-studio-auto-',suffix='.tmp',delete=False) as out:
                    tmp=Path(out.name)
                    json.dump(new_state,out,allow_nan=False,separators=(',',':'))
                os.replace(tmp,path)
            finally:
                if tmp is not None:tmp.unlink(missing_ok=True)
        return profile,status

def png_metadata(png, metadata):
    """Embed telemetry in the same response as the preview, via a PNG text chunk."""
    if not metadata:return png
    payload=b'AllskyStudio\x00'+json.dumps(metadata,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
    chunk=b'tEXt'+payload
    # PNG signature + fixed-length IHDR chunk = 33 bytes.
    return png[:33]+struct.pack('>I',len(payload))+chunk+struct.pack('>I',zlib.crc32(chunk))+png[33:]


class ALLSKYIMAGESTUDIO(ALLSKYMODULEBASE):
    meta_data = {
      "name": "Image Studio",
      "description": "Live histogram and stretch preview with manual or automatic post-processing and optional detail filters.",
      "version": "v0.3.5",
      "module": "allsky_imagestudio",
      "group": "Image Adjustments",
      "testable": "false",
      "centersettings": "false",
      "events": [
        "day",
        "night"
      ],
      "arguments": {
        "iqpanel": "",
        "iqpreview": "false",
        "iqapply": "false",
        "iqstretch": "Linear",
        "iqev": "0",
        "iqblack": "0",
        "iqwhite": "1",
        "iqstrength": "3",
        "iqred": "1",
        "iqgreen": "1",
        "iqblue": "1",
        "iqmode": "Manual",
        "iqcontrastguard": "false",
        "iqdenoise": "0",
        "iqsharpen": "0",
        "iqguide": ""
      },
      "argumentdetails": {
        "iqpanel": {
          "tab": "Live Preview",
          "source": "file",
          "file": "studio_preview.html",
          "type": {
            "fieldtype": "html"
          }
        },
        "iqpreview": {
          "description": "Publish Flow Preview",
          "help": "Publish one pre-stretch snapshot per flow, refreshed at most every 12 seconds. Enable only on a private WebUI.",
          "tab": "Flow Settings",
          "required": "false",
          "type": {
            "fieldtype": "checkbox"
          }
        },
        "iqapply": {
          "description": "Process Output Image",
          "help": "Apply the profile before Overlay and Save Image. Leave off for a preview-only trial.",
          "required": "false",
          "tab": "Flow Settings",
          "type": {
            "fieldtype": "checkbox"
          }
        },
        "iqstretch": {
          "description": "Stretch",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "select",
            "values": "Linear,Asinh,Gamma,Log,Midtones"
          }
        },
        "iqev": {
          "description": "Digital Exposure (EV)",
          "help": "Digital brightness after capture. Does not change the camera exposure time.",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": -4,
            "max": 4,
            "step": 0.01
          }
        },
        "iqblack": {
          "description": "Black Point (0–1)",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0,
            "max": 0.98,
            "step": 0.001
          }
        },
        "iqwhite": {
          "description": "White Point (0–1)",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0.001,
            "max": 1,
            "step": 0.001
          }
        },
        "iqstrength": {
          "description": "Stretch Strength",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0.1,
            "max": 30,
            "step": 0.1
          }
        },
        "iqred": {
          "description": "Red Multiplier",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0.25,
            "max": 4,
            "step": 0.01
          }
        },
        "iqgreen": {
          "description": "Green Multiplier",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0.25,
            "max": 4,
            "step": 0.01
          }
        },
        "iqblue": {
          "description": "Blue Multiplier",
          "required": "false",
          "tab": "Live Preview",
          "type": {
            "fieldtype": "spinner",
            "min": 0.25,
            "max": 4,
            "step": 0.01
          }
        },
        "iqdenoise": {"description": "Denoise (%)", "help": "Gentle single-frame noise reduction before stretch. 0 is off. Start at 20\u201330.", "required": "false", "tab": "Live Preview", "type": {"fieldtype": "spinner", "min": 0, "max": 100, "step": 1}},
        "iqsharpen": {"description": "Sharpen (%)", "help": "Light edge sharpening after stretch. 0 is off. Leave off in fog or noisy scenes.", "required": "false", "tab": "Live Preview", "type": {"fieldtype": "spinner", "min": 0, "max": 100, "step": 1}},
        "iqcontrastguard": {
          "description": "Night Contrast Guard (Experimental)",
          "help": "Limits stretch after sustained loss of compact detail. Nighttime Automatic only. Leave off to retain the previous behavior.",
          "tab": "Flow Settings",
          "required": "false",
          "type": {
            "fieldtype": "checkbox"
          }
        },
        "iqguide": {"tab": "Guide", "source": "local", "html": "<section aria-label=\"Image Studio Guide\" class=\"well\"><h3>Image Studio: Quick Guide</h3><ol><li><strong>Choose Daytime or Nighttime Capture.</strong> Each flow has its own settings. For a live image, enable <strong>Publish Flow Preview</strong> in Flow Settings, then save the module and the flow. Only publish previews on a private WebUI.</li><li><strong>Preview before applying.</strong> In Live Preview, load the current flow image and click <strong>Freeze Frame</strong> to keep the same exposure while you compare. <strong>Show Original</strong> compares before and after. Drag a slider or type a value beside it; both update the same setting.</li><li><strong>Start gently.</strong> In Manual, adjust black and white points without clipping the sky and highlights. Digital EV changes brightness after capture, not camera exposure. Automatic chooses the stretch and levels; <strong>Show effective automatic profile</strong> controls the preview only. Typing a tone value switches the preview to a manual trial without changing the saved processing mode.</li><li><strong>Try detail filters one at a time.</strong> Start with Denoise at 20\u201330% and Sharpen at 0%. Denoise runs before stretch, sharpening after. Check faint stars and noise in a full-resolution image before committing. The Pi reports filter times only when processing an output image.</li><li><strong>Save once in the module, then Save Flow.</strong> Leave <strong>Process Output Image</strong> off for preview-only tests. Enable it when you want the changes in new saved frames. Existing images are not rewritten. <strong>Cancel</strong> discards the dialog changes.</li></ol><p><strong>Night Contrast Guard:</strong> Optional, night Automatic only. It can limit stretch when contrast stays low; it does not remove fog or control the camera.</p><p><strong>Flow order:</strong> Place Studio after analysis modules such as star and meteor detection, before Overlay and Save Image.</p></section>", "type": {"fieldtype": "html"}},
        "iqmode": {
          "description": "Processing Mode",
          "help": "Automatic adjusts white balance, levels, digital exposure and stretch. Camera exposure and gain are still controlled by Allsky.",
          "tab": "Flow Settings",
          "required": "false",
          "type": {
            "fieldtype": "select",
            "values": "Automatic,Manual"
          }
        }
      }
    }

    def run(self):
        manual = {k:self.params.get('iq'+k,self.params.get(k,default))
                  for k,default in PARAM_DEFAULTS.items()}
        image=getattr(allsky_shared,'image',None)
        apply=is_on(manual['apply'])
        preview=is_on(self.params.get('iqpreview'))
        if not (apply or preview):
            return 'Image Studio: pass-through (output and preview off)'
        phase=capture_phase(self.event)
        debug=getattr(self,'debugmode',False)
        mode=str(self.params.get('iqmode','Manual'))
        notes=[]
        settings=manual
        timings={}
        detail={k:number(manual,k,0,0,100) for k in ('denoise','sharpen')}
        metadata={'mode':mode,'camera':capture_data(),'timing':timings,'detail':detail}
        if mode=='Automatic':
            started=time.perf_counter()
            try:
                if not phase:
                    raise ValueError('unknown capture flow')
                protect=is_on(self.params.get('iqcontrastguard'))
                settings,status=automatic_profile(image,phase,Path(allsky_shared.ALLSKY_TMP),debug,protect,timings)
                status,_,guard_status=status.partition(' | ')
                if guard_status:
                    metadata['contrast_guard']=guard_status
                    notes.append(guard_status)
                metadata.update({'profile':settings,'status':status})
                notes.append(status)
            except (OSError,ValueError,TypeError,AttributeError,RuntimeError,MemoryError) as e:
                settings=PARAM_DEFAULTS
                metadata.update({'profile':settings,'status':'held: controller unavailable'})
                notes.append(f'automatic controller skipped ({e})')
            finally:
                timings['auto_ms']=round((time.perf_counter()-started)*1000,2)
        if not apply:
            notes.append('pass-through (Apply off)')
        else:
            def timed(key, fn, *args):
                started=time.perf_counter()
                try:
                    return fn(*args)
                finally:
                    timings[key]=round((time.perf_counter()-started)*1000,2)

            try:
                work=image
                if detail['denoise'] and cv2 is not None:
                    work=timed('denoise_ms',detail_filter,work,detail['denoise'])
                work=timed('stretch_ms',process,work,settings)
                if detail['sharpen'] and cv2 is not None:
                    work=timed('sharpen_ms',detail_filter,work,detail['sharpen'],True)
                if cv2 is None and any(detail.values()):
                    notes.append('detail filters skipped (OpenCV unavailable)')
                allsky_shared.image=work
                notes.append('profile applied')
            except (ValueError,TypeError,RuntimeError,MemoryError) as e:
                notes.append(f'input left unchanged ({e})')
            except Exception as e:
                if cv2 is None or not isinstance(e,cv2.error):
                    raise
                notes.append('OpenCV error; input left unchanged')
        if timings:
            timings['total_ms']=round(sum(timings.get(k,0.) for k in
                ('auto_ms','denoise_ms','stretch_ms','sharpen_ms')),2)
        # Filters and stretch are non-mutating; preview uses the same original frame.
        if preview and not debug and phase and image is not None:
            try:
                current=Path(allsky_shared.ALLSKY_TMP)/'current_images'
                if write_preview(image,current,phase,metadata=metadata):
                    notes.append('preview refreshed')
            except (OSError,ValueError,RuntimeError,AttributeError,MemoryError) as e:
                notes.append(f'preview skipped ({e})')
            except Exception as e:
                if cv2 is None or not isinstance(e,cv2.error):
                    raise
                notes.append('preview encoding failed')
        return 'Image Studio: '+'; '.join(notes)

def imagestudio(params,event):
    return ALLSKYIMAGESTUDIO(params,event).run()
