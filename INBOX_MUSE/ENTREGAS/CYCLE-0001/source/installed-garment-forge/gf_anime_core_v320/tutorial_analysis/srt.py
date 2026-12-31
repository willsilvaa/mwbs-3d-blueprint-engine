import re
def parse_srt(text):
    blocks=re.split(r'\n\s*\n',text.strip()) if text.strip() else []
    out=[]
    pat=re.compile(r'(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})')
    for block in blocks:
        lines=block.splitlines()
        hit=next(((i,pat.search(line)) for i,line in enumerate(lines) if pat.search(line)),None)
        if not hit: continue
        i,m=hit; v=list(map(int,m.groups()))
        start=v[0]*3600+v[1]*60+v[2]+v[3]/1000
        end=v[4]*3600+v[5]*60+v[6]+v[7]/1000
        out.append({'start_seconds':start,'end_seconds':end,'text':' '.join(lines[i+1:]).strip()})
    return out
