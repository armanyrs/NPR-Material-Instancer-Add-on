"""Pure-Python native ShaderNodeGroup lifecycle for Universal Material Instancer."""
import bpy
from .expose_parameter_node import _on_depsgraph_update_post


def _cleanup_legacy_asset_library():
    """Cleanly removes any legacy 'Universal Material Instancer' asset library from v2.0.1 upgrades."""
    try:
        libs = bpy.context.preferences.filepaths.asset_libraries
        old = libs.get("Universal Material Instancer")
        if old is not None:
            libs.remove(old)
    except Exception:
        pass


def register():
    _cleanup_legacy_asset_library()
    if _on_depsgraph_update_post not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update_post)


def unregister():
    if _on_depsgraph_update_post in bpy.app.handlers.depsgraph_update_post:
        try:
            bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph_update_post)
        except ValueError:
            pass
