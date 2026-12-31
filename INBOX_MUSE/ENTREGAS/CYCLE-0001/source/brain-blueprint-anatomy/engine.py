"""MWBS Blueprint Engine V1: deterministic 3D wireframe and pre-construction QA.
Python stdlib only. Never claims that a provisional skeleton is a final model.
"""
import hashlib
import json
import math
from collections import Counter,defaultdict
from pathlib import Path

SCHEMA="mwbs.blueprint.spec.v1"
BUNDLE="mwbs.blueprint.bundle.v1"
KINDS=("architecture","character","garment","hard_surface")
GENERATORS=("house_envelope","human_landmarks","human_torso_shell","garment_torso_loft","optic_loft","scope_mount_guide","measured_mesh")
VIEWS=("front","back","left","right","top","bottom","perspective")
def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def sha(v):
    return hashlib.sha256(canonical(v).encode("utf-8")).hexdigest()
def dim(v,name):
    v=float(v)
    if not math.isfinite(v) or not .002<=v<=250:raise ValueError("invalid measured metres: "+name)
    return v
def ident(v):
    if not isinstance(v,str) or not 2<=len(v)<=64 or not all(c.isalnum() or c in "_-" for c in v):raise ValueError("invalid ID")
    return v

def example(kind):
    if kind not in KINDS:raise ValueError("unknown blueprint kind")
    if kind=="architecture":
        p={"width":6.0,"length":8.0,"wall_height":3.0,"roof_height":4.1}
        comps=[("static_shell","house_envelope",False)]
        steps=["Pesquisar plantas, medidas e vistas ortográficas","Definir fundação, perímetro, alturas, cortes e aberturas",
               "Planejar vãos de portas e janelas antes da extrusão","Extrudar paredes com loops e vértices compartilhados",
               "Conectar estrutura do telhado e elementos estáticos","Validar acessos, espessuras, UV, materiais e QA multivista"]
        missing=["wall_thickness","door_openings","window_openings","real_roof_structure"]
    elif kind=="character":
        p={"height":1.78,"shoulder_span":.46,"arm_span":1.74}
        comps=[("anatomical_guide","human_landmarks",False),("torso_volume_guide","human_torso_shell",False)]
        steps=["Calibrar referências de corpo frente, lateral, costas","Localizar juntas, crânio, ombros, quadril e dedos",
               "Planejar loops de deformação e conexões da superfície","Construir volume orgânico em malha conectada",
               "Planejar cabelo enraizado, roupas, rig e UV","Testar poses, deformação, colisão, visual e exportação"]
        missing=["face_geometry","limb_volume_profiles","deformation_loops","fingers","hair_root","rig"]
    elif kind=="garment":
        p={"chest_width":.52,"torso_length":.70,"depth":.24}
        comps=[("shirt_torso_guide","garment_torso_loft",False)]
        steps=["Escanear corpo na pose correta e obter medidas","Desenhar molde, costuras e folgas em vistas ortográficas",
               "Extrudar loops conectados próximos ao corpo","Construir mangas e gola a partir de bordas compartilhadas",
               "Aplicar colisores, simulação física, espessura e UV","Verificar dobras, penetração, deformação e QA visual"]
        missing=["body_scan","neckline","sleeve_patterns","seam_layout","cloth_colliders"]
    else:
        p={"length":.315,"radial_segments":24,"front_radius":.041,"tube_radius":.026,"rear_radius":.030}
        comps=[("optical_housing","optic_loft",False),("mount_guide","scope_mount_guide",True)]
        steps=["Pesquisar design real, profundidade, montagens e lentes","Definir eixo óptico, distâncias e perfis de anéis",
               "Construir corpo de malha conectada por extrusão de loops","Separar ajustes e partes com movimento independente",
               "Adicionar aberturas e mecanismos com tolerâncias reais","Testar oito vistas, conexões, materiais, retículo e Unity"]
        missing=["lens_assembly","reticle_optics","turret_design","mount_screws","material_references"]
    return {"schema":SCHEMA,"project_id":"demo_"+kind,"label":"PROTOTIPO DEMONSTRATIVO "+kind,
            "kind":kind,"units":"m","stage":"PROTOTYPE","parameters":p,
            "measurement_evidence":"synthetic_demo",
            "references":[{"view":"front","origin":"SYNTHETIC_DEMO","verified":False}],
            "components":[{"id":i,"generator":g,"moving":m,"connection":"separate_mechanism" if m else "continuous_topology"} for i,g,m in comps],
            "steps":steps,"unresolved":missing,"approved_for_production":False}

def validate(spec):
    if not isinstance(spec,dict) or spec.get("schema")!=SCHEMA:raise ValueError("unsupported spec")
    if spec.get("kind") not in KINDS:raise ValueError("unknown kind")
    ident(spec.get("project_id"))
    if spec.get("units")!="m":raise ValueError("blueprint units must be metres")
    if spec.get("stage") not in ("DRAFT","PROTOTYPE","REVIEW","APPROVED"):raise ValueError("invalid stage")
    for k,v in spec.get("parameters",{}).items():dim(v,k)
    comps=spec.get("components",[])
    if not comps or len({ident(x.get("id")) for x in comps})!=len(comps):raise ValueError("duplicate or empty component")
    for c in comps:
        if c.get("generator") not in GENERATORS or not isinstance(c.get("moving"),bool):
            raise ValueError("untrusted component generator or motion")
        if c.get("connection") not in ("continuous_topology","separate_mechanism"):
            raise ValueError("missing connection policy")
    references=spec.get("references",[])
    if not isinstance(references,list):raise ValueError("invalid references")
    for r in references:
        if r.get("view") not in VIEWS:raise ValueError("invalid reference view")
    holds=[]
    verified=[r for r in references if r.get("verified") is True and r.get("origin") not in ("",None,"SYNTHETIC_DEMO")]
    if not {"front","left","top"}.issubset({r["view"] for r in verified}):holds.append("verified_front_side_top_references_missing")
    if spec.get("measurement_evidence") not in ("measured","calibrated_scan"):holds.append("physical_dimensions_unverified")
    if spec.get("unresolved"):holds.append("technical_details_unresolved")
    if spec.get("stage")!="APPROVED" or spec.get("approved_for_production") is not True:
        holds.append("human_blueprint_approval_missing")
    return holds

def edges_from_faces(faces,extra=()):
    s=set()
    for f in faces:
        for i in range(len(f)):
            a,b=f[i],f[(i+1)%len(f)]
            if a==b:raise ValueError("face has collapsed edge")
            s.add(tuple(sorted((a,b))))
    for a,b in extra:
        if a==b:raise ValueError("degenerate edge")
        s.add(tuple(sorted((a,b))))
    return [list(e) for e in sorted(s)]

def house(p):
    w=dim(p["width"],"width");l=dim(p["length"],"length")
    h=dim(p["wall_height"],"wall_height");r=dim(p["roof_height"],"roof_height")
    if r<=h+.05:raise ValueError("ridge below roof")
    v=[[-w/2,-l/2,0],[w/2,-l/2,0],[w/2,l/2,0],[-w/2,l/2,0],
       [-w/2,-l/2,h],[w/2,-l/2,h],[w/2,l/2,h],[-w/2,l/2,h],
       [0,-l/2,r],[0,l/2,r]]
    f=[[3,2,1,0],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],
       [4,5,8],[7,9,6],[7,4,8,9],[5,6,9,8]]
    return v,edges_from_faces(f),f

def joints(p):
    h=dim(p["height"],"height");s=dim(p["shoulder_span"],"shoulder_span");span=dim(p["arm_span"],"arm_span")
    if span<=s:raise ValueError("arm span shorter than shoulders")
    z=lambda x:round(x*h,6)
    v=[[0,0,z(.96)],[0,0,z(.86)],[0,0,z(.77)],[-s/2,0,z(.78)],[s/2,0,z(.78)],
       [-span*.35,0,z(.77)],[span*.35,0,z(.77)],[-span/2,0,z(.76)],[span/2,0,z(.76)],
       [0,0,z(.55)],[-.13,0,z(.52)],[.13,0,z(.52)],[-.13,0,z(.29)],[.13,0,z(.29)],
       [-.13,0,z(.04)],[.13,0,z(.04)]]
    e=[[0,1],[1,2],[2,3],[2,4],[3,5],[5,7],[4,6],[6,8],[2,9],
       [9,10],[9,11],[10,12],[12,14],[11,13],[13,15]]
    return v,e,[]

def human_torso_shell(p):
    h=dim(p["height"],"height");shoulders=dim(p["shoulder_span"],"shoulder_span")
    v=[]
    for z,width,depth in ((h*.54,shoulders*.67,.22),(h*.67,shoulders*.90,.27),(h*.79,shoulders,.22)):
        a=width/2;b=depth/2
        v.extend([[-a,-b,z],[0,-b,z],[a,-b,z],[a,0,z],[a,b,z],[0,b,z],[-a,b,z],[-a,0,z]])
    f=[]
    for ring in range(2):
        for i in range(8):
            j=(i+1)%8;f.append([ring*8+i,ring*8+j,(ring+1)*8+j,(ring+1)*8+i])
    return v,edges_from_faces(f),f

def garment(p):
    width=dim(p["chest_width"],"chest_width");h=dim(p["torso_length"],"torso_length");depth=dim(p["depth"],"depth")
    v=[]
    for z,m in ((0,.87),(h*.5,.96),(h,1)):
        a=width*m/2;b=depth*m/2
        v.extend([[-a,-b,z],[0,-b,z],[a,-b,z],[a,0,z],[a,b,z],[0,b,z],[-a,b,z],[-a,0,z]])
    f=[]
    for ring in range(2):
        for i in range(8):
            j=(i+1)%8;f.append([ring*8+i,ring*8+j,(ring+1)*8+j,(ring+1)*8+i])
    return v,edges_from_faces(f),f

def optic(p):
    n=dim(p["radial_segments"],"radial_segments")
    if int(n)!=n or not 8<=int(n)<=96:raise ValueError("radial segments require integer 8..96")
    n=int(n);length=dim(p["length"],"length")
    r1=dim(p["front_radius"],"front_radius");mid=dim(p["tube_radius"],"tube_radius");r2=dim(p["rear_radius"],"rear_radius")
    prof=[(-length/2,r1),(-length*.41,r1*.92),(-length*.24,mid),
          (length*.13,mid),(length*.4,r2),(length/2,r2)]
    v=[[radius*math.cos(2*math.pi*i/n),y,radius*math.sin(2*math.pi*i/n)]
       for y,radius in prof for i in range(n)]
    faces=[]
    for row in range(len(prof)-1):
        for i in range(n):
            j=(i+1)%n;faces.append([row*n+i,row*n+j,(row+1)*n+j,(row+1)*n+i])
    faces.extend([list(reversed(range(n))),list(range((len(prof)-1)*n,len(prof)*n))])
    return v,edges_from_faces(faces),faces

def mount(p):
    radius=dim(p["tube_radius"],"tube_radius");length=dim(p["length"],"length")
    w=radius*2.7;d=length*.25
    v=[[-w/2,-d,-radius],[w/2,-d,-radius],[w/2,d,-radius],[-w/2,d,-radius],
       [-w/2,-d,-radius*2],[w/2,-d,-radius*2],[w/2,d,-radius*2],[-w/2,d,-radius*2]]
    f=[[3,2,1,0],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]]
    return v,edges_from_faces(f),f

GEOM=dict(house_envelope=house,human_landmarks=joints,human_torso_shell=human_torso_shell,garment_torso_loft=garment,optic_loft=optic,scope_mount_guide=mount)

def measured_mesh(component):
    """Measured or proposed explicit 3D wireframe, without inferring an optical prop template.
    Each part has a finite bounded vertex/edge/face list and is QA audited downstream.
    """
    points=component.get("vertices")
    polygons=component.get("faces",[])
    extra=component.get("extra_edges",[])
    if not isinstance(points,list) or not 4<=len(points)<=6000:
        raise ValueError("measured_mesh: 4..6000 explicit vertices required")
    if not isinstance(polygons,list) or len(polygons)>12000:
        raise ValueError("measured_mesh: invalid face count")
    if not isinstance(extra,list) or len(extra)>12000:
        raise ValueError("measured_mesh: invalid extra edge count")
    verts=[]
    for p in points:
        if not isinstance(p,(tuple,list)) or len(p)!=3:
            raise ValueError("measured_mesh: invalid XYZ point")
        a=[float(x) for x in p]
        if any(not math.isfinite(v) or abs(v)>250 for v in a):
            raise ValueError("measured_mesh: nonfinite or out-of-bounds point")
        verts.append(a)
    faces=[]
    for f in polygons:
        if not isinstance(f,list) or not 3<=len(f)<=64:
            raise ValueError("measured_mesh: invalid polygon")
        faces.append([int(i) for i in f])
    edges=edges_from_faces(faces,extra)
    return verts,edges,faces

def audit(part):
    verts=part["vertices"];edges=part["edges"];faces=part["faces"]
    if not verts:raise ValueError("empty geometry")
    for pt in verts:
        if len(pt)!=3 or any(not math.isfinite(float(c)) for c in pt):raise ValueError("invalid XYZ")
    if len({tuple(x) for x in verts})!=len(verts):raise ValueError("duplicate vertices")
    graph=defaultdict(list)
    for a,b in edges:
        if a==b or min(a,b)<0 or max(a,b)>=len(verts):raise ValueError("invalid edges")
        graph[a].append(b);graph[b].append(a)
    counts=Counter()
    for face in faces:
        if len(set(face))<3 or any(i<0 or i>=len(verts) for i in face):raise ValueError("invalid faces")
        for k in range(len(face)):
            a,b=face[k],face[(k+1)%len(face)]
            counts[tuple(sorted((a,b)))]+=1
    unseen=set(range(len(verts)));components=0
    while unseen:
        components+=1
        frontier=[unseen.pop()]
        while frontier:
            for other in graph[frontier.pop()]:
                if other in unseen:
                    unseen.remove(other);frontier.append(other)
    mins=[min(x[i] for x in verts) for i in range(3)]
    maxs=[max(x[i] for x in verts) for i in range(3)]
    return {"vertices":len(verts),"edges":len(edges),"faces":len(faces),
            "components":components,"boundary_edges":sum(n==1 for n in counts.values()),
            "nonmanifold_edges":sum(n>2 for n in counts.values()),
            "bbox_min":mins,"bbox_max":maxs}

def compile_spec(spec):
    holds=validate(spec)
    result=[]
    for c in spec["components"]:
        v,e,f=measured_mesh(c) if c["generator"]=="measured_mesh" else GEOM[c["generator"]](spec["parameters"])
        part={"id":c["id"],"generator":c["generator"],"moving":c["moving"],
              "connection":c["connection"],"vertices":v,"edges":e,"faces":f}
        part["audit"]=audit(part)
        if part["audit"]["components"]!=1 or part["audit"]["nonmanifold_edges"]!=0:
            raise ValueError("bad topology in "+part["id"])
        result.append(part)
    data={"schema":BUNDLE,"project_id":spec["project_id"],"kind":spec["kind"],
          "units":"m","spec_sha256":sha(spec),"stage":spec["stage"],"parts":result,
          "unresolved":spec.get("unresolved",[]),
          "gates":{"preconstruction_geometry":"PASS","reference_review":"HOLD" if holds else "PENDING_REVIEW",
                   "production_build":"HOLD","export":"HOLD","holds":holds},
          "semantic_note":"Spatial preconstruction guide, not a production-quality finished model"}
    data["bundle_sha256"]=sha(data)
    return data

def verify_bundle(b):
    if b.get("schema")!=BUNDLE or b.get("bundle_sha256")!=sha({k:v for k,v in b.items() if k!="bundle_sha256"}):
        raise ValueError("bundle digest mismatch")
    for p in b["parts"]:
        if audit(p)!=p["audit"]:raise ValueError("geometry audit mismatch "+p["id"])
    return True

def compare_candidate(b,observed,tolerance=.01):
    verify_bundle(b)
    actual={x["id"]:x for x in observed.get("parts",[])}
    results=[];ok=True
    for p in b["parts"]:
        o=actual.get(p["id"])
        if not o or not o.get("vertices"):
            results.append({"part":p["id"],"pass":False,"problem":"part missing"});ok=False;continue
        pts=o["vertices"];ref=p["audit"]
        mins=[min(x[i] for x in pts) for i in range(3)]
        maxs=[max(x[i] for x in pts) for i in range(3)]
        delta=max(abs(z-y) for arr0,arr1 in ((mins,ref["bbox_min"]),(maxs,ref["bbox_max"])) for z,y in zip(arr0,arr1))
        count_matches=(len(pts)==len(p["vertices"]))
        exact=max(math.dist(x,y) for x,y in zip(pts,p["vertices"])) if count_matches else None
        # This comparator validates an exact *scaffold*, not an independently
        # retopologised final production mesh. BBox alone is insufficient.
        # Missing edge/face evidence must NEVER be treated as a validated wireframe.
        topology_matches=(
            "edges" in o and "faces" in o
            and {tuple(sorted(x)) for x in o["edges"]}=={tuple(sorted(x)) for x in p["edges"]}
            and o["faces"]==p["faces"]
        )
        good=count_matches and delta<=tolerance and exact<=tolerance and topology_matches
        ok=ok and good
        results.append({"part":p["id"],"pass":good,"bbox_deviation_m":delta,
                        "guide_deviation_m":exact,"vertex_count_match":count_matches,
                        "provided_topology_matches":topology_matches,"tolerance_m":tolerance})
    return {"schema":"mwbs.blueprint.geometry_comparison.v1","geometry_pass":ok,
            "parts":results,"production_approved":False}

def tutorial(spec,bundle):
    lines=["# MWBS Blueprint — "+spec["label"],"",
           "**Status: gabarito de pre-construcao, NAO modelo final.**","",
           "Tipo: "+spec["kind"]+" | unidades: metros | eixo vertical: Z",
           "Spec SHA256: "+bundle["spec_sha256"],
           "Blueprint SHA256: "+bundle["bundle_sha256"],"",
           "## Dimensoes e procedencia"]
    for k,v in spec["parameters"].items():
        unit="segments" if k=="radial_segments" else "m"
        lines.append("- "+k+": "+str(v)+" "+unit+" ("+spec.get("measurement_evidence","unverified")+")")
    lines.extend(["","## Referencias multivista"])
    for r in spec["references"]:
        lines.append("- "+r["view"]+"; fonte="+str(r.get("origin"))+"; verificada="+str(r.get("verified")))
    if not spec["references"]:lines.append("- Ausentes: falta pesquisar e medir referências reais.")
    lines.extend(["","## Tutorial passo a passo"])
    for i,s in enumerate(spec["steps"],1):lines.append(str(i)+". "+s+". Conferir dimensoes e comparacao do guia antes de prosseguir.")
    lines.extend(["","## Partes e topologia"])
    for p in bundle["parts"]:
        a=p["audit"]
        lines.append("- "+p["id"]+": "+str(a["vertices"])+" vertices, "+str(a["faces"])+" faces, "
                     +str(a["components"])+" componente conectado. Movimento independente: "+str(p["moving"]))
    lines.extend(["","## Pendencias antes da construcao definitiva"])
    for h in bundle["gates"]["holds"]:lines.append("- HOLD: "+h)
    lines.extend(["","## QA e liberacao",
                  "- Validar imagens frontal/lateral/superior e escala mensuravel, incluindo geometria oculta incerta.",
                  "- Checar conectividade, dimensoes, espessuras, encaixes, e geometria nao-manifold.",
                  "- Separar apenas mecanismos ou deformacoes que exigem movimento independente.",
                  "- Comparar oito angulos, topologia e colisao. Sem QA aprovado nao exportar.",
                  "- Aprovacao humana deve vincular o hash do blueprint atual; revisao invalida aprovacao.",
                  "","Nenhum wireframe elimina a incerteza de referencias insuficientes."])
    return "\n".join(lines)+"\n"

def save_spec_bundle(spec,folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    if folder.is_symlink():raise ValueError("symbolic output forbidden")
    b=compile_spec(spec)
    items={"spec.json":canonical(spec),"blueprint.json":canonical(b),
           "tutorial.md":tutorial(spec,b),
           "qa_preconstruction.json":json.dumps(b["gates"],ensure_ascii=False,indent=2)}
    for name,value in items.items():
        path=folder/name;temp=folder/(name+".tmp")
        temp.write_text(value,encoding="utf-8");temp.replace(path)
    return b