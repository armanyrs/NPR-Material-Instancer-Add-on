"""
Material Parameter Operators & Shader Add Menu (100% Native ShaderNodeGroup):
- Shift+A -> 'Expose Parameter' (spawns native ShaderNodeGroup with smooth mouse-follow)
- Rename Parameter (1-click in N-Panel, in addition to native F2 on the Node Group)
- Sync Missing Parameters onto newly assigned objects
- Unexpose Parameter ([X]) across all objects
- Safe Unused Tracked Property Cleanup
"""
import bpy
from ..core.parameter_manager import (
    get_exposed_parameters_from_tree,
    rename_parameter_in_tree_and_objects,
    sync_missing_parameters_on_object,
    unexpose_parameter,
    cleanup_custom_property_from_objects,
    purge_all_unused_properties,
)
from ..nodes.expose_parameter_node import create_pending_param_node_tree


def get_target_node_tree(context, node=None):
    """Finds the active ShaderNodeTree being edited."""
    sdata = getattr(context, "space_data", None)
    if sdata and getattr(sdata, "tree_type", "") == 'ShaderNodeTree' and getattr(sdata, "edit_tree", None):
        return sdata.edit_tree
    if node and hasattr(node, "id_data"):
        if isinstance(node.id_data, bpy.types.ShaderNodeTree):
            return node.id_data
        if isinstance(node.id_data, bpy.types.Material) and node.id_data.node_tree:
            return node.id_data.node_tree
        if hasattr(node.id_data, "node_tree") and node.id_data.node_tree:
            return node.id_data.node_tree
    obj = getattr(context, "active_object", None)
    if obj and getattr(obj, "active_material", None) and obj.active_material.node_tree:
        return obj.active_material.node_tree
    return None


class MI_OT_AddExposeParameter(bpy.types.Operator):
    """Spawn a native Expose Parameter Node Group at cursor (connect to any socket to auto-expose)"""
    bl_idname = "mi.add_expose_parameter"
    bl_label = "Expose Parameter"
    bl_description = "Add a native Expose Parameter Node Group; connect it to any socket to expose it per-object"
    bl_options = {'REGISTER', 'UNDO'}

    use_transform: bpy.props.BoolProperty(
        name="Use Transform",
        default=True,
        options={'HIDDEN'},
    )

    @classmethod
    def poll(cls, context):
        return get_target_node_tree(context) is not None

    def execute(self, context):
        tree = get_target_node_tree(context)
        if not tree or not hasattr(tree, "nodes"):
            self.report({'ERROR'}, "No active Shader Node Tree found.")
            return {'CANCELLED'}

        for n in tree.nodes:
            n.select = False

        grp = tree.nodes.new('ShaderNodeGroup')
        grp.node_tree = create_pending_param_node_tree()
        grp.label = "Expose Parameter"
        grp.width = 180
        grp.show_options = False

        sdata = getattr(context, "space_data", None)
        if sdata and hasattr(sdata, "cursor_location"):
            grp.location = (float(sdata.cursor_location[0]), float(sdata.cursor_location[1]))

        grp.select = True
        tree.nodes.active = grp
        return {'FINISHED'}

    def invoke(self, context, event):
        res = self.execute(context)
        if res != {'FINISHED'}:
            return res

        if self.use_transform and not getattr(bpy.app, "background", False):
            try:
                if hasattr(bpy.ops.node, "translate_attach_remove_on_cancel"):
                    bpy.ops.node.translate_attach_remove_on_cancel('INVOKE_DEFAULT')
                elif hasattr(bpy.ops.node, "translate_attach"):
                    bpy.ops.node.translate_attach('INVOKE_DEFAULT')
            except RuntimeError:
                pass
        return {'FINISHED'}


class MI_OT_RenameParameter(bpy.types.Operator):
    """Renames an exposed parameter everywhere (Node Group, Attribute, and all Object Custom Properties)"""
    bl_idname = "mi.rename_parameter"
    bl_label = "Rename Parameter"
    bl_description = "Rename this parameter across the Node Group and all objects while preserving values"
    bl_options = {'REGISTER', 'UNDO'}

    old_name: bpy.props.StringProperty(name="Current Name", options={'HIDDEN', 'SKIP_SAVE'})
    new_name: bpy.props.StringProperty(name="New Name", default="", options={'SKIP_SAVE'})

    def invoke(self, context, event):
        self.new_name = self.old_name
        return context.window_manager.invoke_props_dialog(self, width=300)

    def check(self, context):
        return True

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "new_name", text="Name")

        clean = self.new_name.strip()
        tree = get_target_node_tree(context)
        if not clean:
            row = layout.row()
            row.alert = True
            row.label(text="Name cannot be empty.", icon='ERROR')
        elif tree and clean.lower() != self.old_name.strip().lower():
            existing = {k.lower() for k in get_exposed_parameters_from_tree(tree).keys()}
            if clean.lower() in existing:
                row = layout.row()
                row.alert = True
                row.label(text=f"'{clean}' already exists in this material.", icon='ERROR')

    def execute(self, context):
        tree = get_target_node_tree(context)
        if not tree:
            self.report({'ERROR'}, "Active shader node tree not found.")
            return {'CANCELLED'}

        ok, msg = rename_parameter_in_tree_and_objects(tree, self.old_name, self.new_name, context=context)
        if ok:
            self.report({'INFO'}, msg)
            return {'FINISHED'}
        self.report({'WARNING'}, msg)
        return {'CANCELLED'}


class MI_OT_SyncObjectParameters(bpy.types.Operator):
    """Initialize missing Material Parameters on the active object using saved material defaults"""
    bl_idname = "mi.sync_object_parameters"
    bl_label = "Sync Missing Parameters"
    bl_description = "Initialize any missing exposed parameters on the active object"
    bl_options = {'REGISTER', 'UNDO'}

    property_key: bpy.props.StringProperty(
        name="Property Key",
        default="",
        options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        obj = getattr(context, "active_object", None)
        return obj is not None and getattr(obj, "active_material", None) is not None

    def execute(self, context):
        obj = context.active_object
        mat = obj.active_material
        synced = sync_missing_parameters_on_object(
            obj, mat, context=context, only_key=self.property_key or None
        )
        if synced > 0:
            self.report({'INFO'}, f"Synced {synced} parameter(s) onto '{obj.name}'.")
        else:
            self.report({'INFO'}, f"All parameters are already synced on '{obj.name}'.")
        return {'FINISHED'}


class MI_OT_UnexposeParameter(bpy.types.Operator):
    """Removes an exposed parameter node from the Master Material and cleans up object properties"""
    bl_idname = "mi.unexpose_parameter"
    bl_label = "Unexpose Parameter"
    bl_description = "Remove this parameter node from the material and clean up its custom property across objects"
    bl_options = {'REGISTER', 'UNDO'}

    property_key: bpy.props.StringProperty(name="Property Key")

    def execute(self, context):
        node_tree = get_target_node_tree(context)
        if not node_tree:
            self.report({'ERROR'}, "Active shader node tree not found.")
            return {'CANCELLED'}

        success, msg = unexpose_parameter(node_tree, self.property_key)
        cleaned_count = cleanup_custom_property_from_objects(node_tree, self.property_key, context)

        if success or cleaned_count > 0:
            self.report({'INFO'}, f"Removed '{self.property_key}' (cleaned from {cleaned_count} object(s)).")
            return {'FINISHED'}

        self.report({'WARNING'}, msg)
        return {'CANCELLED'}


class MI_OT_CleanUnusedProperties(bpy.types.Operator):
    """Purges tracked Material Instancer properties no longer used by any assigned shader node"""
    bl_idname = "mi.clean_unused_properties"
    bl_label = "Clean Unused Properties"
    bl_description = "Remove unused Material Instancer properties without touching unrelated custom properties"
    bl_options = {'REGISTER', 'UNDO'}

    property_key: bpy.props.StringProperty(name="Property Key", default="", options={'SKIP_SAVE'})

    def execute(self, context):
        if self.property_key:
            node_tree = get_target_node_tree(context)
            count = cleanup_custom_property_from_objects(node_tree, self.property_key, context)
            self.report({'INFO'}, f"Cleaned unused property '{self.property_key}' from {count} object(s).")
        else:
            total = purge_all_unused_properties(context)
            self.report({'INFO'}, f"Purged {total} unused Material Instancer property/properties.")
        return {'FINISHED'}


def draw_add_parameter_menu(self, context):
    """Appends 'Expose Parameter' to Shader Editor's Shift+A / Search Add menu."""
    sdata = getattr(context, "space_data", None)
    if not sdata or getattr(sdata, "tree_type", "") != 'ShaderNodeTree':
        return

    layout = self.layout
    layout.separator()
    layout.operator_context = 'INVOKE_DEFAULT'
    props = layout.operator("mi.add_expose_parameter", text="Expose Parameter")
    props.use_transform = True
