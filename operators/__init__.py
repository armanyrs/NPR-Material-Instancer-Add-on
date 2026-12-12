"""Operators and menus for Universal Material Instancer (pure-Python Shift+A menu)."""
import bpy
from .expose_parameter import (
    MI_OT_AddExposeParameter,
    MI_OT_RenameParameter,
    MI_OT_SyncObjectParameters,
    MI_OT_UnexposeParameter,
    MI_OT_CleanUnusedProperties,
    draw_add_parameter_menu,
)
from .jump_to_custom_props import MI_OT_JumpToCustomProps

classes = (
    MI_OT_AddExposeParameter,
    MI_OT_RenameParameter,
    MI_OT_SyncObjectParameters,
    MI_OT_UnexposeParameter,
    MI_OT_CleanUnusedProperties,
    MI_OT_JumpToCustomProps,
)


def _get_shader_add_menu():
    """Returns NODE_MT_shader_node_add_all on Blender 4.0+/5.x, or NODE_MT_add on Blender 3.6."""
    if hasattr(bpy.types, "NODE_MT_shader_node_add_all"):
        return bpy.types.NODE_MT_shader_node_add_all
    if hasattr(bpy.types, "NODE_MT_add"):
        return bpy.types.NODE_MT_add
    return None


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    add_menu = _get_shader_add_menu()
    if add_menu is not None:
        add_menu.append(draw_add_parameter_menu)


def unregister():
    add_menu = _get_shader_add_menu()
    if add_menu is not None:
        try:
            add_menu.remove(draw_add_parameter_menu)
        except (ValueError, Exception):
            pass
    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except (RuntimeError, ValueError):
            pass
