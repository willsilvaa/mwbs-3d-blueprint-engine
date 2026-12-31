# SPDX-License-Identifier: MIT
"""Garment Forge V315: Wikimedia Commons licensed image lookup + silhouette-based loop reconstruction.
This is a constrained 2.5D visual-hull approximation, not photogrammetry or exact reverse engineering.
Requires Python 3.11+, numpy, opencv-python. Does not need Blender.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "GarmentForgeResearch/0.1 (local 3D education tool; Commons API)"
EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
MAX_IMAGE_BYTES = 12 * 1024 * 1024

def _get(url: str, max_bytes: int = 2 * 1024 * 1024) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,image/*"})
    with urllib.request.urlopen(request, timeout=18) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https" or final.hostname not in ("commons.wikimedia.org", "upload.wikimedia.org", "thumb.wikimedia.org"):
            raise RuntimeError("Untrusted redirect host")
        blob = response.read(max_bytes + 1)
        if len(blob) > max_bytes:
            raise ValueError("Download exceeds size limit")
        return blob

def _plain(value):
    return re.sub(r"<[^>]+>", "", html.unescape(str(value or ""))).strip()

def commons_search(query: str, limit: int = 18) -> list[dict]:
    if not 2 <= len(query) <= 90:
        raise ValueError("Query must have 2..90 characters")
    params = {"action":"query", "generator":"search", "gsrsearch":query,
              "gsrnamespace":"6", "gsrlimit":str(min(30,max(1,limit))), "prop":"imageinfo",
              "iiprop":"url|size|extmetadata", "iiurlwidth":"900", "format":"json", "formatversion":"2"}
    endpoint = API + "?" + urllib.parse.urlencode(params)
    data = json.loads(_get(endpoint).decode("utf8"))
    if data.get("error"):
        raise RuntimeError("Commons API: "+str(data["error"])[:240])
    results = []
    for page in data.get("query",{}).get("pages",[]):
        info = (page.get("imageinfo") or [{}])[0]
        title = page.get("title","")
        if not title.lower().endswith(EXTENSIONS):
            continue
        extra = info.get("extmetadata") or {}
        license_name = _plain((extra.get("LicenseShortName") or {}).get("value",""))
        if not re.search(r"cc.?by|cc0|public domain|cc.?sa|pd-|^pd$",license_name,re.I):
            continue
        url = info.get("thumburl") or info.get("url")
        if not url or not url.startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
            continue
        results.append({"title":title, "url":url, "original_url":info.get("url"),
                        "license":license_name, "license_url":_plain((extra.get("LicenseUrl") or {}).get("value","")),
                        "artist":_plain((extra.get("Artist") or {}).get("value",""))[:300],
                        "attribution":_plain((extra.get("Attribution") or {}).get("value",""))[:400],
                        "page":info.get("descriptionurl",""),
                        "width":info.get("width"), "height":info.get("height")})
    return results

def choose_ref(records, view: str):
    terms = ("front", "frontal", "anterior", "face", "elevation") if view == "front" else ("side", "profile", "lateral", "right", "left", "elevation")
    candidates = sorted(records, key=lambda r: (not any(w in r["title"].lower() for w in terms), len(r["title"])))
    return candidates[0] if candidates else None

def download_image(ref: dict, output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    blob = _get(ref["url"], MAX_IMAGE_BYTES)
    if not (blob[:3] == b"\xff\xd8\xff" or blob[:8] == b"\x89PNG\r\n\x1a\n" or blob[:4]==b"RIFF"):
        raise ValueError("Unsupported or mismatched raster image")
    output.write_bytes(blob)
    return hashlib.sha256(blob).hexdigest()

def read_silhouette(file: Path, rows: int = 30):
    import cv2
    import numpy as np
    img = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
    if img is None or len(img.shape) != 3 or img.shape[1] < 24 or img.shape[0] < 24:
        raise ValueError("Cannot read raster RGB(A) image")
    H,W=img.shape[:2]
    scale=min(1.,640. / max(H,W))
    if scale < 1:
        img=cv2.resize(img,(int(W*scale),int(H*scale)),interpolation=cv2.INTER_AREA)
    if img.shape[2] == 4 and np.any(img[:,:,3] < 250):
        mask=(img[:,:,3] > 90).astype("uint8")*255
    else:
        rgb=img[:,:,:3].astype("float32")
        h,w=rgb.shape[:2]
        corners=np.concatenate([rgb[:max(4,h//10),:max(4,w//10)].reshape(-1,3),
            rgb[:max(4,h//10),-max(4,w//10):].reshape(-1,3),
            rgb[-max(4,h//10):,:max(4,w//10)].reshape(-1,3),
            rgb[-max(4,h//10):,-max(4,w//10):].reshape(-1,3)],axis=0)
        bg=np.median(corners,axis=0)
        delta=np.linalg.norm(rgb-bg[None,None,:],axis=2)
        mask=(delta>max(34.,float(np.percentile(delta,90))*0.16)).astype("uint8")*255
    kernel=np.ones((3,3),dtype="uint8")
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,kernel)
    n,lab,stats,_=cv2.connectedComponentsWithStats(mask,8)
    if n < 2:raise ValueError("No foreground component")
    largest=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
    area=int(stats[largest,cv2.CC_STAT_AREA])
    if area < max(120, mask.size*0.005):
        raise ValueError("Foreground too small")
    mask=(lab==largest)
    ys,xs=np.where(mask)
    xmin,xmax=int(xs.min()),int(xs.max())
    ymin,ymax=int(ys.min()),int(ys.max())
    height=max(1,ymax-ymin)
    xcenter=(xmin+xmax)/2
    samples=[]
    for k in range(rows):
        y=int(round(ymax-(height*(k+0.5)/rows)))
        band=mask[max(ymin,y-2):min(ymax+1,y+3),:]
        found=np.where(band.any(axis=0))[0]
        if found.size < 2:
            samples.append(None)
        else:
            left,right=float(found.min()),float(found.max())
            samples.append((0.5*(left+right)-xcenter,0.5*(right-left)))
    if all(q is None for q in samples):raise ValueError("No silhouette spans")
    for i,v in enumerate(samples):
        if v is None:
            nearest=min((j for j in range(rows) if samples[j] is not None),key=lambda j:abs(j-i))
            samples[i]=samples[nearest]
    return {"samples":samples, "height_px":height, "bbox_px":[xmin,ymin,xmax,ymax],
            "fg_ratio":round(area/mask.size,4), "size_px":[int(img.shape[1]),int(img.shape[0])]}

def build_job(front: Path, side: Path|None, query: str, height_m: float|None,
              depth_ratio: float, source_records:list, rows:int=30, cols:int=40):
    if height_m is not None and not 0.05 <= height_m <= 50:
        raise ValueError("height_m must be between 0.05 and 50")
    if not 0.12 <= depth_ratio <= 1.8:raise ValueError("Invalid inferred depth ratio")
    a=read_silhouette(front,rows)
    b=read_silhouette(side,rows) if side else None
    vertical=height_m if height_m is not None else 1.0
    hscale=vertical/a["height_px"]
    # The same dimension from two images only if they share the same model/scale.
    side_scale=vertical/b["height_px"] if b else None
    loops=[]
    for i in range(rows):
        xcenter,halfwidth=a["samples"][i]
        if b:
            ycenter,halfdepth=b["samples"][i]
            yr=max(0.001, halfdepth*side_scale)
            cy=ycenter*side_scale
        else:
            yr=max(0.001,halfwidth*hscale*depth_ratio)
            cy=0.
        rx=max(0.001,halfwidth*hscale)
        cx=xcenter*hscale
        z=(i+0.5)*vertical/rows
        section=[[round(cx+rx*math.cos(2*math.pi*j/cols),6),
                  round(cy+yr*math.sin(2*math.pi*j/cols),6), round(z,6)] for j in range(cols)]
        loops.append(section)
    source=[]
    for i,item in enumerate(source_records):
        source.append({"source_id":str(i+1),"kind":"image","url":item.get("url"),
                       "sha256":item.get("sha256"),"license":item.get("license"),
                       "status":"ACCEPTED_REFERENCE" if item.get("license") or item.get("kind")=="user_input" else "LICENSE_REVIEW",
                       "filename":item.get("filename"),"artist":item.get("artist"),
                       "attribution":item.get("attribution"),"source_page":item.get("page"),
                       "view":item.get("view")})
    obs=[{"name":"front_silhouette","state":"OBSERVED","confidence":0.65,"source_ids":["1"],
          "value":{"bbox_px":a["bbox_px"],"coverage":a["fg_ratio"]}},
         {"name":"scale","state":"USER_PARAMETER" if height_m is not None else "DEFAULT",
          "confidence":1.0 if height_m is not None else 0.0,
          "source_ids":[],"value":vertical,"uncertainty":"normalized/no metric scale" if height_m is None else "height supplied, not verified"}]
    if b:obs.append({"name":"side_silhouette","state":"OBSERVED","confidence":0.65,"source_ids":["2"],
                     "value":{"bbox_px":b["bbox_px"],"coverage":b["fg_ratio"]}})
    else:obs.append({"name":"depth","state":"INFERRED","confidence":0.15,
                    "source_ids":[],"value":{"depth_ratio":depth_ratio},"uncertainty":"no side view"})
    job={"schema_version":"0.1.0","job_id":"GF315_"+hashlib.sha256((query+str(front)+str(side)).encode()).hexdigest()[:14],
         "query":query,"category":"generic_silhouette_loft",
         "units":"m" if height_m else "normalized",
         "sources":source,"observations":obs,
         "geometry":{"loops":loops,"cyclic":True,"faces_expected":(rows-1)*cols,
                     "vertices_expected":rows*cols,"open_top_bottom":True,"method":"front-side-visual-hull-elliptical-loft"},
         "qa":{"overall":"WARN","gates":[{"gate":"REFERENCE","status":"WARN","detail":"variant match and semantic view orientation unverified"},
             {"gate":"SCALE","status":"WARN" if height_m is None else "PASS","detail":"metric height is user provided" if height_m else "normalized only"},
             {"gate":"DEPTH","status":"WARN" if not b else "PASS","detail":"inferred" if not b else "measured from supplied side silhouette"},
             {"gate":"BLENDER","status":"NOT_RUN"}]},
         "limitations":["Generalized cross-sections; not a mechanically complete object",
                        "Exact depth and topology cannot be recovered from one image",
                        "Input search results need human same-variant and view verification",
                        "Imported wireframe must pass visual/multiview QA"]}
    return job

def cli(argv=None):
    ap=argparse.ArgumentParser()
    ap.add_argument("--query",required=True)
    ap.add_argument("--out",required=True)
    ap.add_argument("--front")
    ap.add_argument("--side")
    ap.add_argument("--height-m",type=float)
    ap.add_argument("--depth-ratio",type=float,default=0.55)
    ap.add_argument("--rows",type=int,default=30)
    ap.add_argument("--cols",type=int,default=40)
    ap.add_argument("--search-only",action="store_true")
    args=ap.parse_args(argv)
    if not 8<=args.rows<=128 or not 12<=args.cols<=128:raise ValueError("Invalid sample resolution")
    out=Path(args.out).resolve()
    out.parent.mkdir(parents=True,exist_ok=True)
    if args.search_only:
        hits=commons_search(args.query)
        out.write_text(json.dumps({"query":args.query,"results":hits},ensure_ascii=False,indent=2),encoding="utf8")
        print(json.dumps({"status":"SEARCH_COMPLETE","count":len(hits),"output":str(out)}))
        return
    sources=[]
    if args.front:
        front=Path(args.front).resolve()
        if not front.is_file():raise FileNotFoundError(front)
        sources.append({"url":None,"license":None,"kind":"user_input","sha256":hashlib.sha256(front.read_bytes()).hexdigest(),"filename":front.name,"view":"front"})
    else:
        hits=commons_search(args.query+" front view")
        selected=choose_ref(hits,"front")
        if selected is None:raise ValueError("No licensed Commons front-view image found: supply --front manually")
        front=out.parent/(out.stem+"_front"+Path(urllib.parse.urlparse(selected["url"]).path).suffix.lower())
        selected["sha256"]=download_image(selected,front)
        selected["filename"]=front.name;selected["view"]="front";sources.append(selected)
    side=None
    if args.side:
        side=Path(args.side).resolve()
        if not side.is_file():raise FileNotFoundError(side)
        sources.append({"url":None,"license":None,"kind":"user_input","sha256":hashlib.sha256(side.read_bytes()).hexdigest(),"filename":side.name,"view":"side"})
    job=build_job(front,side,args.query,args.height_m,args.depth_ratio,sources,args.rows,args.cols)
    out.write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"status":"WIRE_LOOPS_GENERATED","output":str(out),"vertices":job["geometry"]["vertices_expected"],"faces":job["geometry"]["faces_expected"],"qa":job["qa"]["overall"],"source":sources[0].get("page") or str(front)}))

if __name__=="__main__":
    try:cli()
    except Exception as ex:
        print(json.dumps({"status":"FAILED","error":str(ex)}),file=sys.stderr)
        raise SystemExit(2)
