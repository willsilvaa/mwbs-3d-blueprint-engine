bl_info = {
    "name": "Varredura de Malha e Rig",
    "author": "Super Hero Royale",
    "version": (0, 5, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Barra lateral > Varredura",
    "description": "Inspeciona geometria e influência de grupos sem alterar a malha",
    "category": "Mesh",
}

import bpy
import bmesh
import numpy as np
import os
import subprocess
from bpy.props import FloatProperty, StringProperty
from bpy.types import Operator, Panel


def candidate_vertices(obj, names, threshold, region_name=""):
    tokens = [s.strip().casefold() for s in names.split(",") if s.strip()]
    matching = {g.index for g in obj.vertex_groups
                if not g.name.startswith(("MWBS_", "QA_"))
                and any(token in g.name.casefold() for token in tokens)}
    region_name = region_name.strip()
    region = obj.vertex_groups.get(region_name) if region_name else None
    if region_name and region is None:
        raise ValueError("Grupo de região não encontrado: " + region_name)
    ids = []
    for vertex in obj.data.vertices:
        inside = region is None or any(g.group == region.index and g.weight > 0
                                       for g in vertex.groups)
        if inside and matching and sum(g.weight for g in vertex.groups
                            if g.group in matching) > threshold:
            ids.append(vertex.index)
    return ids, len(matching)


def inspect_mesh(obj, names, threshold, region_name=""):
    mesh = obj.data
    edge_indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("edge_index", edge_indices)
    counts = np.bincount(edge_indices, minlength=len(mesh.edges))
    ids, group_count = candidate_vertices(obj, names, threshold, region_name)
    without_groups = sum(not vertex.groups for vertex in mesh.vertices)
    return {
        "vertices": len(mesh.vertices), "faces": len(mesh.polygons),
        "boundaries": int((counts == 1).sum()),
        "loose_edges": int((counts == 0).sum()),
        "non_manifold": int((counts > 2).sum()),
        "unweighted": without_groups, "candidates": len(ids),
        "group_count": group_count,
    }


class MESH_OT_mwbs_scan(Operator):
    bl_idname = "mesh.mwbs_scan"
    bl_label = "Analisar malha selecionada"
    bl_description = "Conta problemas potenciais sem editar o modelo"

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == "MESH" and context.mode == "OBJECT"

    def execute(self, context):
        wm = context.window_manager
        try:
            result = inspect_mesh(context.active_object, wm.mwbs_scan_groups,
                                  wm.mwbs_scan_threshold, wm.mwbs_scan_region)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        wm.mwbs_scan_result = (
            f"{result['vertices']} vértices | {result['faces']} faces\n"
            f"Bordas: {result['boundaries']} | Sem face: {result['loose_edges']} | "
            f"3+ faces: {result['non_manifold']}\n"
            f"Sem grupo: {result['unweighted']} | Grupos encontrados: {result['group_count']}\n"
            f"Acima do limite: {result['candidates']}"
        )
        self.report({'INFO'}, "Análise concluída; veja o painel Varredura")
        return {'FINISHED'}


class MESH_OT_mwbs_show_candidates(Operator):
    bl_idname = "mesh.mwbs_show_candidates"
    bl_label = "Mostrar candidatos em vermelho"
    bl_description = "Cria um grupo de diagnóstico e abre pintura de pesos sem mudar os pesos dos ossos"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == "MESH" and context.mode == "OBJECT"

    def execute(self, context):
        obj = context.active_object
        wm = context.window_manager
        try:
            ids, count = candidate_vertices(obj, wm.mwbs_scan_groups,
                                             wm.mwbs_scan_threshold, wm.mwbs_scan_region)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        if not count or not ids:
            self.report({'WARNING'}, "Nenhum candidato encontrado para os filtros informados")
            return {'CANCELLED'}
        # Vertex-group memberships live in the mesh; isolate shared data first.
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        marker = obj.vertex_groups.new(name="MWBS_Diagnostico")
        marker.add(ids, 1.0, 'REPLACE')
        obj.vertex_groups.active_index = marker.index
        wm.mwbs_scan_result = f"Candidatos exibidos: {len(ids)}\nGrupo: {marker.name}"
        bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
        self.report({'INFO'}, f"{len(ids)} candidatos marcados no grupo {marker.name}")
        return {'FINISHED'}


class MESH_OT_mwbs_copy_for_repair(Operator):
    bl_idname = "mesh.mwbs_copy_for_repair"
    bl_label = "Criar cópia para reparo"
    bl_description = "Duplica a malha com materiais, grupos e modificadores; mantém o original intacto"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == 'MESH' and context.mode == 'OBJECT'

    def execute(self, context):
        original = context.active_object
        duplicate = original.copy()
        duplicate.data = original.data.copy()
        duplicate.name = original.name + "_MWBS_Reparo"
        context.collection.objects.link(duplicate)
        original.select_set(False)
        duplicate.select_set(True)
        context.view_layer.objects.active = duplicate
        self.report({'INFO'}, "Cópia criada; o original permanece intacto")
        return {'FINISHED'}


class MESH_OT_mwbs_select_region(Operator):
    bl_idname = "mesh.mwbs_select_region"
    bl_label = "Selecionar região do grupo"
    bl_description = "Seleciona vértices do grupo de região para inspeção e segmentação manual"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == 'MESH' and context.mode == 'OBJECT'

    def execute(self, context):
        obj = context.active_object
        name = context.window_manager.mwbs_scan_region.strip()
        group = obj.vertex_groups.get(name) if name else None
        if group is None:
            self.report({'ERROR'}, "Informe um grupo de região existente")
            return {'CANCELLED'}
        ids = {v.index for v in obj.data.vertices
               if any(g.group == group.index and g.weight > 0 for g in v.groups)}
        if not ids:
            self.report({'WARNING'}, "O grupo não contém vértices")
            return {'CANCELLED'}
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        bpy.ops.object.mode_set(mode='EDIT')
        context.tool_settings.mesh_select_mode = (True, False, False)
        bpy.ops.mesh.select_all(action='DESELECT')
        editable = bmesh.from_edit_mesh(obj.data)
        for vertex in editable.verts:
            if vertex.index in ids:
                vertex.select_set(True)
        bmesh.update_edit_mesh(obj.data, loop_triangles=False, destructive=False)
        self.report({'INFO'}, f"{len(ids)} vértices selecionados para revisão")
        return {'FINISHED'}


class MESH_OT_mwbs_segment_region(Operator):
    bl_idname = "mesh.mwbs_segment_region"
    bl_label = "Extrair prévia do recorte"
    bl_description = "Isola faces completas do grupo numa cópia para inspeção; preserva o objeto de origem"
    bl_options = {'REGISTER', 'UNDO'}
    region_name: StringProperty(name="Grupo da região", default="")
    weight_threshold: FloatProperty(name="Limite de peso", default=0.5, min=0, max=1)

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == 'MESH' and context.mode == 'OBJECT'

    def execute(self, context):
        source = context.active_object
        region_name = self.region_name.strip()
        region = source.vertex_groups.get(region_name) if region_name else None
        if region is None:
            self.report({'ERROR'}, "Informe um grupo de região existente")
            return {'CANCELLED'}

        mask = [False] * len(source.data.vertices)
        for vertex in source.data.vertices:
            for membership in vertex.groups:
                if membership.group == region.index and membership.weight >= self.weight_threshold:
                    mask[vertex.index] = True
                    break
        face_ids = {face.index for face in source.data.polygons
                    if all(mask[index] for index in face.vertices)}
        if not face_ids or len(face_ids) == len(source.data.polygons):
            self.report({'WARNING'}, "O limite não encontrou uma região parcial com faces completas")
            return {'CANCELLED'}

        collection = context.collection
        source_was_hidden = source.hide_get()
        objects_before = {obj.as_pointer() for obj in context.scene.objects}
        duplicate = source.copy()
        duplicate.data = source.data.copy()
        duplicate.name = source.name + "_MWBS_Segmento_TMP"
        collection.objects.link(duplicate)
        previous_mode = tuple(context.tool_settings.mesh_select_mode)
        try:
            bpy.ops.object.select_all(action='DESELECT')
            duplicate.select_set(True)
            context.view_layer.objects.active = duplicate
            context.tool_settings.mesh_select_mode = (False, False, True)
            bpy.ops.object.mode_set(mode='EDIT')
            bm = bmesh.from_edit_mesh(duplicate.data)
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            for face in bm.faces:
                face.select_set(False)
            for face in bm.faces:
                face.select_set(face.index in face_ids)
            bm.select_flush_mode()
            bmesh.update_edit_mesh(duplicate.data, loop_triangles=False, destructive=False)
            bpy.ops.mesh.separate(type='SELECTED')
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception as exc:
            if context.mode != 'OBJECT':
                bpy.ops.object.mode_set(mode='OBJECT')
            for obj in list(context.scene.objects):
                if obj.as_pointer() not in objects_before:
                    data = obj.data if obj.type == 'MESH' else None
                    bpy.data.objects.remove(obj, do_unlink=True)
                    if data and data.users == 0:
                        bpy.data.meshes.remove(data)
            source.hide_set(source_was_hidden)
            source.select_set(True)
            context.view_layer.objects.active = source
            context.tool_settings.mesh_select_mode = previous_mode
            self.report({'ERROR'}, "Falha ao extrair prévia: " + str(exc)[:180])
            return {'CANCELLED'}
        context.tool_settings.mesh_select_mode = previous_mode

        created = [obj for obj in context.scene.objects
                   if obj.as_pointer() not in objects_before and obj is not duplicate]
        if not created or duplicate.name not in bpy.data.objects:
            for obj in created + ([duplicate] if duplicate.name in bpy.data.objects else []):
                data = obj.data if obj.type == 'MESH' else None
                bpy.data.objects.remove(obj, do_unlink=True)
                if data and data.users == 0:
                    bpy.data.meshes.remove(data)
            source.hide_set(source_was_hidden)
            source.select_set(True)
            context.view_layer.objects.active = source
            self.report({'ERROR'}, "O Mixar não criou a cópia segmentada")
            return {'CANCELLED'}
        segment = created[-1]
        segment.name = source.name + "_MWBS_Segmento"
        segment["mwbs_source_object"] = source.name
        segment["mwbs_source_hidden_before_preview"] = source_was_hidden
        segment["mwbs_region_group"] = region_name
        segment["mwbs_region_faces"] = len(face_ids)
        data = duplicate.data
        bpy.data.objects.remove(duplicate, do_unlink=True)
        if data.users == 0:
            bpy.data.meshes.remove(data)
        source.hide_set(True)
        bpy.ops.object.select_all(action='DESELECT')
        segment.hide_set(False)
        segment.select_set(True)
        context.view_layer.objects.active = segment
        self.report({'INFO'}, f"Prévia isolada: {len(face_ids)} faces; origem preservada")
        return {'FINISHED'}


class MESH_OT_mwbs_restore_segment_source(Operator):
    bl_idname = "mesh.mwbs_restore_segment_source"
    bl_label = "Restaurar modelo completo"
    bl_description = "Oculta a prévia e restaura a visibilidade anterior do modelo de origem"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return (obj is not None and obj.type == 'MESH'
                and "mwbs_source_object" in obj and context.mode == 'OBJECT')

    def execute(self, context):
        segment = context.active_object
        source = bpy.data.objects.get(segment.get("mwbs_source_object", ""))
        if source is None:
            self.report({'ERROR'}, "O objeto de origem da prévia não está na cena")
            return {'CANCELLED'}
        segment.hide_set(True)
        source.hide_set(bool(segment.get("mwbs_source_hidden_before_preview", False)))
        bpy.ops.object.select_all(action='DESELECT')
        source.select_set(True)
        context.view_layer.objects.active = source
        self.report({'INFO'}, "Prévia ocultada; visibilidade original restaurada")
        return {'FINISHED'}


class MESH_OT_mwbs_meshlab_preview(Operator):
    bl_idname = "mesh.mwbs_meshlab_preview"
    bl_label = "Gerar prévia de limpeza OBJ"
    bl_description = "Executa PyMeshLab externamente em arquivo separado; não preserva rig"

    def execute(self, context):
        wm = context.window_manager
        worker = bpy.path.abspath(wm.mwbs_worker_path)
        source = bpy.path.abspath(wm.mwbs_source_path)
        output = bpy.path.abspath(wm.mwbs_output_path)
        if not all((wm.mwbs_worker_path.strip(), wm.mwbs_source_path.strip(), wm.mwbs_output_path.strip())):
            self.report({'ERROR'}, "Informe o arquivo de operação, a origem e a saída")
            return {'CANCELLED'}
        if not os.path.isfile(worker) or not os.path.isfile(source):
            self.report({'ERROR'}, "Arquivo de operação ou origem não encontrado")
            return {'CANCELLED'}
        try:
            result = subprocess.run([wm.mwbs_python_path, worker, source, output, '--clean'],
                                    capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.report({'ERROR'}, "Falha ao executar PyMeshLab: " + str(exc)[:180])
            return {'CANCELLED'}
        if result.returncode:
            self.report({'ERROR'}, "PyMeshLab: " + (result.stderr or result.stdout)[-240:])
            return {'CANCELLED'}
        wm.mwbs_scan_result = "Prévia OBJ salva. Rig e pesos não são preservados.\n" + result.stdout.strip()
        self.report({'INFO'}, "Prévia salva; revise geometria e UV antes de usar")
        return {'FINISHED'}


class VIEW3D_PT_mwbs_scan(Panel):
    bl_label = "Varredura de Malha e Rig"
    bl_idname = "VIEW3D_PT_mwbs_scan"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Varredura"

    def draw(self, context):
        layout = self.layout
        wm = context.window_manager
        layout.label(text="1. Análise de malha e pesos")
        layout.prop(wm, "mwbs_scan_groups")
        layout.prop(wm, "mwbs_scan_region")
        layout.prop(wm, "mwbs_scan_threshold")
        layout.operator("mesh.mwbs_scan", icon='VIEWZOOM')
        layout.operator("mesh.mwbs_show_candidates", icon='GROUP_VERTEX')
        layout.separator()
        layout.label(text="2. Reparo e segmentação")
        layout.operator("mesh.mwbs_copy_for_repair", icon='DUPLICATE')
        layout.operator("mesh.mwbs_select_region", icon='RESTRICT_SELECT_OFF')
        layout.prop(wm, "mwbs_segment_threshold")
        segment_op = layout.operator("mesh.mwbs_segment_region", icon='MOD_BOOLEAN')
        segment_op.region_name = wm.mwbs_scan_region
        segment_op.weight_threshold = wm.mwbs_segment_threshold
        layout.operator("mesh.mwbs_restore_segment_source", icon='LOOP_BACK')
        box = layout.box()
        box.label(text="Prévia externa PyMeshLab")
        box.prop(wm, "mwbs_python_path")
        box.prop(wm, "mwbs_worker_path")
        box.prop(wm, "mwbs_source_path")
        box.prop(wm, "mwbs_output_path")
        box.operator("mesh.mwbs_meshlab_preview")
        box.label(text="OBJ não preserva rig ou pesos.", icon='ERROR')
        for line in wm.mwbs_scan_result.splitlines():
            layout.label(text=line)
        layout.label(text="Bordas podem ser costuras de UV.", icon='INFO')
        layout.label(text="Candidatos precisam de revisão visual.")


_CLASSES = (MESH_OT_mwbs_scan, MESH_OT_mwbs_show_candidates,
            MESH_OT_mwbs_copy_for_repair, MESH_OT_mwbs_select_region,
            MESH_OT_mwbs_segment_region, MESH_OT_mwbs_restore_segment_source,
            MESH_OT_mwbs_meshlab_preview, VIEW3D_PT_mwbs_scan)


def register():
    bpy.types.WindowManager.mwbs_python_path = StringProperty(name="Python 3.11", default="python")
    bpy.types.WindowManager.mwbs_worker_path = StringProperty(
        name="Operação PyMeshLab", subtype='FILE_PATH',
        default=os.path.join(os.path.expanduser("~"), "RECONSTRUÇÃO MOCKUP", "SuperHeroRoyaleUnity", "Tools", "MixarVarredura", "meshlab_worker.py"))
    bpy.types.WindowManager.mwbs_source_path = StringProperty(name="Origem", subtype='FILE_PATH')
    bpy.types.WindowManager.mwbs_output_path = StringProperty(name="Saída OBJ", subtype='FILE_PATH')
    bpy.types.WindowManager.mwbs_scan_groups = StringProperty(
        name="Nomes dos grupos", default="Hand, Forearm, Index, Thumb, Pinky, Ring, Mid",
        description="Trechos dos nomes dos grupos a analisar, separados por vírgulas")
    bpy.types.WindowManager.mwbs_scan_threshold = FloatProperty(
        name="Limite de influência", default=0.25, min=0, max=1)
    bpy.types.WindowManager.mwbs_scan_region = StringProperty(
        name="Grupo da região", default="",
        description="Opcional: restringir a um grupo de vértices já existente")
    bpy.types.WindowManager.mwbs_segment_threshold = FloatProperty(
        name="Limite para recorte", default=0.5, min=0, max=1,
        description="Cada face isolada deve ter todos os vértices acima deste peso")
    bpy.types.WindowManager.mwbs_scan_result = StringProperty(default="")
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.WindowManager.mwbs_scan_groups
    del bpy.types.WindowManager.mwbs_scan_region
    del bpy.types.WindowManager.mwbs_segment_threshold
    del bpy.types.WindowManager.mwbs_scan_threshold
    del bpy.types.WindowManager.mwbs_scan_result
    del bpy.types.WindowManager.mwbs_python_path
    del bpy.types.WindowManager.mwbs_worker_path
    del bpy.types.WindowManager.mwbs_source_path
    del bpy.types.WindowManager.mwbs_output_path
