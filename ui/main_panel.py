"""
Shader Editor Sidebar (N-Panel > 'Material Instancer').
Clean inspector to tweak per-object Material Parameters, sync new objects,
clean unused tracked properties, and jump to Object > Custom Properties.
"""
import bpy
from ..core.parameter_manager import (
    get_exposed_parameters_from_tree,
    get_unused_tracked_keys,
)


class MI_PT_MainPanel(bpy.types.Panel):
    """Sidebar Panel for Material Instancer in the Shader Editor"""
    bl_space_type = 'NODE_EDITOR'
    bl_region_type = 'UI'
    bl_category = 'Material Instancer'
    bl_label = "Material Instancer"

    @classmethod
    def poll(cls, context):
        sdata = getattr(context, "space_data", None)
        return sdata and getattr(sdata, "tree_type", "") == 'ShaderNodeTree'

    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        if not obj or obj.type != 'MESH':
            layout.label(text="Select a Mesh Object", icon='OBJECT_DATA')
            return

        mat = obj.active_material
        if not mat or not mat.node_tree:
            layout.label(text=f"Object: {obj.name}", icon='OBJECT_DATAMODE')
            layout.label(text="No material on this object.", icon='INFO')
            return

        # Material Header
        box_mat = layout.box()
        box_mat.label(text=f"Material: {mat.name}", icon='MATERIAL')

        # Exposed Parameters List
        exposed = get_exposed_parameters_from_tree(mat.node_tree)
        missing = [k for k in exposed if k not in obj]

        box_params = layout.box()
        box_params.label(text=f"Parameters ({len(exposed)})", icon='PROPERTIES')

        if missing:
            row_sync = box_params.row()
            row_sync.scale_y = 1.2
            op_sync_all = row_sync.operator(
                "mi.sync_object_parameters",
                text=f"Sync Missing Parameters ({len(missing)})",
                icon='FILE_REFRESH',
            )
            op_sync_all.property_key = ""

        if not exposed:
            col_tip = box_params.column(align=True)
            col_tip.label(text="Drag wire from any socket >", icon='NODETREE')
            col_tip.label(text="search 'Expose Parameter'", icon='VIEWZOOM')
            col_tip.separator()
            col_tip.label(text="Or Shift+A > Expose Parameter", icon='ADD')
            col_tip.label(text="Press F2 on node to rename", icon='GREASEPENCIL')
        else:
            col_p = box_params.column(align=True)
            for attr_key, info in exposed.items():
                row = col_p.row(align=True)
                if attr_key in obj:
                    row.prop(obj, f'["{attr_key}"]', text=info['label'])
                else:
                    row.label(text=f"{info['label']} (Not synced)", icon='ERROR')
                    op_sync = row.operator("mi.sync_object_parameters", text="", icon='FILE_REFRESH')
                    op_sync.property_key = attr_key

                op_ren = row.operator("mi.rename_parameter", text="", icon='GREASEPENCIL')
                op_ren.old_name = attr_key

                op_del = row.operator("mi.unexpose_parameter", text="", icon='X')
                op_del.property_key = attr_key

        # Unused / Dangling Tracked Properties (safe — ignores unrelated custom props)
        dangling_keys = get_unused_tracked_keys(obj)
        if dangling_keys:
            layout.separator()
            box_unused = layout.box()
            row_u = box_unused.row(align=True)
            row_u.label(text=f"Unused Properties ({len(dangling_keys)})", icon='INFO')
            op_clean_all = row_u.operator("mi.clean_unused_properties", text="Clean All", icon='TRASH')
            op_clean_all.property_key = ""

            col_u = box_unused.column(align=True)
            for dk in dangling_keys:
                row_dk = col_u.row(align=True)
                row_dk.label(text=dk, icon='DOT')
                op_dk = row_dk.operator("mi.clean_unused_properties", text="", icon='X')
                op_dk.property_key = dk

        layout.separator()

        # Direct button to jump to Object > Custom Properties
        box_jump = layout.box()
        row_jump = box_jump.row(align=True)
        row_jump.scale_y = 1.3
        row_jump.operator("mi.jump_to_custom_props", text="Open Object > Custom Properties", icon='PROPERTIES')
