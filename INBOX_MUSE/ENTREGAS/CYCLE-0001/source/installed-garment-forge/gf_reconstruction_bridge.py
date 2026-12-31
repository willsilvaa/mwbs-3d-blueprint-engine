# SPDX-License-Identifier: MIT
"""V314: safe Blender adapter for a reviewed ReconstructionJob with geometry.loops.
No internet retrieval, camera solver, segmentation or automatic 3D reconstruction.
"""
import json
import math
import os
import bpy
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty
from .extrusion_garment_builder import create_continuous_garment

SUPPORTED_UNITS = {"m": 1.0, "cm": 0.01, "mm": 0.001, "normalized": 1.0}
MAX_JOB_BYTES = 4 * 1024 * 1024

def parse_reconstruction_job(filepath):
    if os.path.getsize(filepath) > MAX_JOB_BYTES:
        raise ValueError("Arquivo acima do limite de 4 MB")
    with open(filepath, "r", encoding="utf-8-sig") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError("Job deve ser um objeto JSON")
    for key in ("schema_version", "job_id", "query", "category", "units", "sources", "observations", "qa"):
        if key not in data:
            raise ValueError("Campo obrigatório ausente: " + key)
    unit = data["units"]
    if unit not in SUPPORTED_UNITS:
        raise ValueError("Unidade não suportada (desconhecida ou não calibrada)")
    geometry = data.get("geometry", {})
    if not isinstance(geometry, dict) or not isinstance(geometry.get("loops"), list):
        raise ValueError("geometry.loops ausente: o pipeline de pesquisa/visão ainda não gera loops")
    loops = geometry["loops"]
    if not 2 <= len(loops) <= 512:
        raise ValueError("Esperados entre 2 e 512 perfis")
    if not isinstance(loops[0], list) or not 3 <= len(loops[0]) <= 2048:
        raise ValueError("O primeiro perfil precisa de 3 a 2048 vértices")
    factor = SUPPORTED_UNITS[unit]
    clean = []
    for ring in loops:
        if not isinstance(ring, list) or len(ring) != len(loops[0]):
            raise ValueError("Todos os perfis precisam ter igual quantidade de vértices")
        section = []
        for vertex in ring:
            if not isinstance(vertex, list) or len(vertex) != 3:
                raise ValueError("Vértice deve ser [x,y,z]")
            coords = tuple(float(c) * factor for c in vertex)
            if not all(math.isfinite(c) and abs(c) < 10000 for c in coords):
                raise ValueError("Coordenadas inválidas ou excessivas")
            section.append(coords)
        clean.append(section)
    return data, clean

class GF_OT_import_reconstruction_job(bpy.types.Operator, ImportHelper):
    """Create original continuous quad wireframe from reviewed section-loop JSON"""
    bl_idname = "garment_forge.import_reconstruction_job"
    bl_label = "Reconstruct from reviewed loops JSON"
    bl_options = {"REGISTER", "UNDO"}
    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def execute(self, context):
        try:
            job, loops = parse_reconstruction_job(self.filepath)
            # The originating draft explicitly does not implement web search or visual analysis.
            root = bpy.data.collections.get("GF_RECONSTRUCTION_STAGING")
            if root is None:
                root = bpy.data.collections.new("GF_RECONSTRUCTION_STAGING")
                context.scene.collection.children.link(root)
            child = bpy.data.collections.new("GFR_" + str(job["job_id"])[:45])
            root.children.link(child)
            name = "GFR_RECON_" + str(job["job_id"])[:45]
            if name in bpy.data.objects:
                name = name + "_" + str(len(bpy.data.objects))
            obj = create_continuous_garment(name, loops, child, cyclic=True)
            obj.display_type = "WIRE"
            obj.show_in_front = True
            obj["gf_reconstruction_qa"] = "HOLD_REFERENCE_VISUAL_AND_TOPOLOGY_REVIEW"
            obj["gf_reconstruction_job_id"] = str(job["job_id"])
            obj["gf_units"] = str(job["units"])
            obj["gf_provenance"] = json.dumps(job.get("sources", []), ensure_ascii=False)[:16000]
            obj["gf_source_status"] = str(job.get("qa", {}).get("overall", "NOT_RUN"))
            obj["gf_generated_by"] = "V314 ordered-loop builder; no online retrieval"
            self.report({"WARNING"}, "Wireframe criado em staging; exige QA, não equivale a reconstrução automática.")
            return {"FINISHED"}
        except Exception as ex:
            self.report({"ERROR"}, "Reconstruction Job: " + str(ex)[:220])
            return {"CANCELLED"}
