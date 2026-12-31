"""MWBS Blueprint Engine sidebar: prototype geometry only. Never exports Unity.
Registered only for project-marked scenes by the canonical Brain bootstrap.
"""
import bpy
from bpy.props import StringProperty, FloatProperty
from bpy.types import Operator,Panel
import sys
from pathlib import Path

BRAIN=Path(__file__).resolve().parents[1]
_PROJECT=str(BRAIN)
_REGISTERED=False

def in_project(context):
    scene=context.scene
    return bool(scene and scene.get("MWBS_BRAIN_CANONICAL","")==_PROJECT)

def load_modules():
    if str(BRAIN) not in sys.path:
        sys.path.insert(0,str(BRAIN))
    from BLUEPRINT_ENGINE import blender_adapter,engine
    return blender_adapter,engine

class MWBS_BP_OT_preview(Operator):
    bl_idname="mwbs_bp.preview"
    bl_label="Criar gabarito wireframe 3D"
    bl_description="Visualiza somente o blueprint aprovado para preview; nao edita assets da Unity"
    bl_options={"REGISTER","UNDO"}
    @classmethod
    def poll(cls,context):return in_project(context)
    def execute(self,context):
        try:
            bp_id=context.scene.mwbs_bp_project_id
            adapter,_=load_modules()
            result=adapter.build_preview(bpy,bp_id,scene=context.scene)
            self.report({"INFO"},"Blueprint "+bp_id+": "+("reutilizado" if result["reused"] else "guia 3D criado")+" (SEM APROVACAO DE PRODUCAO)")
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"},"MWBS Blueprint: "+str(exc)[:220])
            return {"CANCELLED"}

class MWBS_BP_OT_verify(Operator):
    bl_idname="mwbs_bp.verify_guide"
    bl_label="Verificar blueprint e HOLD"
    bl_description="Confere hash, integridade, malhas e pendencias; nao libera producao"
    bl_options={"REGISTER"}
    @classmethod
    def poll(cls,context):return in_project(context)
    def execute(self,context):
        try:
            adapter,_=load_modules()
            bundle=adapter.load_blueprint(context.scene.mwbs_bp_project_id)
            holds=bundle["gates"]["holds"]
            self.report({"INFO"},"Blueprint OK, "+str(len(holds))+" pendencias. PRODUCAO=HOLD")
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"},"Blueprint QA: "+str(exc)[:220])
            return {"CANCELLED"}

class MWBS_BP_PT_panel(Panel):
    bl_label="MWBS Blueprint • Pre-construcao"
    bl_idname="MWBS_BP_PT_panel"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="MWBS Brain"
    @classmethod
    def poll(cls,context):return in_project(context)
    def draw(self,context):
        col=self.layout.column(align=True)
        col.label(text="Projeto e wireframe 3D")
        col.prop(context.scene,"mwbs_bp_project_id",text="Blueprint ID")
        col.label(text="Utilize o ID da tarefa ativa")
        col.operator("mwbs_bp.verify_guide",icon="CHECKMARK")
        col.operator("mwbs_bp.preview",icon="MESH_DATA")
        col.separator()
        col.label(text="Apenas gabarito geometrico")
        col.label(text="Modelo final/Unity: BLOQUEADO")

# --- MWBS Blueprint Anatomy Engine: integração MB-Lab somente leitura ---
def _mwbs_bp_anatomy_adapter():
    import importlib.util
    from pathlib import Path
    path=Path(__file__).resolve().with_name("mblab_adapter.py")
    if not path.is_file():
        raise FileNotFoundError("mblab_adapter.py ausente junto ao blender_panel.py")
    spec=importlib.util.spec_from_file_location("mwbs_bp_mblab_adapter",str(path))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class MWBS_BP_OT_anatomy_audit(Operator):
    bl_idname="mwbs_bp.anatomy_audit"
    bl_label="Auditar anatomia MB-Lab"
    bl_description="Somente leitura: verifica MB-Lab e malha selecionada sem editar geometria"

    def execute(self,context):
        try:
            report=_mwbs_bp_anatomy_adapter().audit_scene(bpy,context)
            status=report["status"]
            print("MWBS_BLUEPRINT_ANATOMY_AUDIT",status,report.get("mesh"))
            if status!="AUDIT_READ_ONLY":
                self.report({"WARNING"},status)
            else:
                self.report({"INFO"},"Malha lida; topologia auditada. QA visual e exportacao: HOLD")
            return {"FINISHED"}
        except Exception as error:
            self.report({"ERROR"},"Anatomy Engine: "+str(error)[:150])
            return {"CANCELLED"}


def _mwbs_bp_live_fit_adapter():
    import importlib.util
    from pathlib import Path
    path=Path(__file__).resolve().with_name("mblab_live_fit.py")
    if not path.is_file():
        raise FileNotFoundError("mblab_live_fit.py ausente junto ao painel")
    spec=importlib.util.spec_from_file_location("mwbs_bp_live_fit",str(path))
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MWBS_BP_OT_anatomy_fit_staging(Operator):
    bl_idname="mwbs_bp.anatomy_fit_staging"
    bl_label="Ajustar MB-Lab em staging"
    bl_description="Ajusta massa/tonus via API MB-Lab, com rollback e exportacao HOLD"

    @classmethod
    def poll(cls,context):
        obj=context.active_object
        return (in_project(context)
                and context.scene.name.startswith("MWBS_BLUEPRINT_ANATOMY_STAGING")
                and obj is not None and obj.type=="MESH")

    def execute(self,context):
        try:
            scene=context.scene
            labels=(("waist_girth","mwbs_bp_waist_cm"),
                    ("chest_girth","mwbs_bp_chest_cm"),
                    ("shoulders_width","mwbs_bp_shoulders_cm"))
            targets={}
            for key,property_name in labels:
                value=float(getattr(scene,property_name))
                if value<=0:
                    raise ValueError("Medidas alvo em cm sao obrigatorias; nenhuma suposicao permitida")
                targets[key]=value/100.0
            tolerances={key:0.003 for key in targets}
            report=_mwbs_bp_live_fit_adapter().run_fit(
                bpy,context.active_object,targets,tolerances,
                rounds=7,apply=True,reference_kind="unverified_manual")
            print("MWBS_BLUEPRINT_ANATOMY_STAGING_FIT",report)
            if report["numeric_qa"]!="PASS":
                self.report({"WARNING"},"Medidas fora de tolerancia; morph restaurado e exportacao HOLD")
                return {"CANCELLED"}
            self.report({"INFO"},"Ajuste de staging aplicado; visual/rig/Unity continuam HOLD")
            return {"FINISHED"}
        except Exception as error:
            self.report({"ERROR"},"Ajuste anatomico: "+str(error)[:150])
            return {"CANCELLED"}


class MWBS_BP_PT_anatomy(Panel):
    bl_idname="MWBS_BP_PT_anatomy"
    bl_label="Blueprint Anatomy | MB-Lab"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="MWBS Brain"
    bl_parent_id="MWBS_BP_PT_panel"
    bl_options={"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls,context):
        return in_project(context)

    def draw(self,context):
        col=self.layout.column(align=True)
        active="MBLab" in context.preferences.addons
        col.label(text="MB-Lab: "+("ATIVO" if active else "INATIVO"))
        obj=context.active_object
        col.label(text="Malha: "+(obj.name[:24] if obj and obj.type=="MESH" else "selecione uma malha"))
        col.operator("mwbs_bp.anatomy_audit",text="Auditar anatomia (leitura)")
        col.label(text="Ajuste automatico: STAGING")
        if context.scene.name.startswith("MWBS_BLUEPRINT_ANATOMY_STAGING"):
            col.prop(context.scene,"mwbs_bp_waist_cm",text="Cintura alvo (cm)")
            col.prop(context.scene,"mwbs_bp_chest_cm",text="Torax alvo (cm)")
            col.prop(context.scene,"mwbs_bp_shoulders_cm",text="Ombros alvo (cm)")
            col.operator("mwbs_bp.anatomy_fit_staging",text="Ajustar massa/tonus (staging)")
        col.label(text="Producao e Unity: HOLD")


CLASSES=(MWBS_BP_OT_preview,MWBS_BP_OT_verify,MWBS_BP_OT_anatomy_audit,MWBS_BP_OT_anatomy_fit_staging,MWBS_BP_PT_panel,MWBS_BP_PT_anatomy)
def register():
    global _REGISTERED
    if _REGISTERED:return
    bpy.types.Scene.mwbs_bp_project_id=StringProperty(name="Blueprint ID",default="",
        description="ID do projeto sob BR_Brain/BLUEPRINT_ENGINE/projects")
    bpy.types.Scene.mwbs_bp_waist_cm=FloatProperty(name="Cintura alvo em cm",default=0.0,min=0.0,max=250.0,precision=3)
    bpy.types.Scene.mwbs_bp_chest_cm=FloatProperty(name="Torax alvo em cm",default=0.0,min=0.0,max=250.0,precision=3)
    bpy.types.Scene.mwbs_bp_shoulders_cm=FloatProperty(name="Ombros alvo em cm",default=0.0,min=0.0,max=250.0,precision=3)
    for cls in CLASSES:bpy.utils.register_class(cls)
    _REGISTERED=True
def unregister():
    global _REGISTERED
    if not _REGISTERED:return
    for cls in reversed(CLASSES):bpy.utils.unregister_class(cls)
    for name in ("mwbs_bp_waist_cm","mwbs_bp_chest_cm","mwbs_bp_shoulders_cm"):
        if hasattr(bpy.types.Scene,name):
            delattr(bpy.types.Scene,name)
    if hasattr(bpy.types.Scene,"mwbs_bp_project_id"):
        del bpy.types.Scene.mwbs_bp_project_id
    _REGISTERED=False
