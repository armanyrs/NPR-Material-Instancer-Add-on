"""Native ShaderNodeGroup & Link-Drag Search lifecycle for Universal Material Instancer."""
import bpy
from .expose_parameter_node import (
    _on_depsgraph_update_post,
    _on_load_post,
    _ensure_template_timer,
)


def register():
    if _on_depsgraph_update_post not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update_post)
    if _on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load_post)

    # Defer template group creation until bpy.data is writable (safe during Blender startup)
    bpy.app.timers.register(_ensure_template_timer, first_interval=0.1)


def unregister():
    if _on_depsgraph_update_post in bpy.app.handlers.depsgraph_update_post:
        try:
            bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph_update_post)
        except ValueError:
            pass
    if _on_load_post in bpy.app.handlers.load_post:
        try:
            bpy.app.handlers.load_post.remove(_on_load_post)
        except ValueError:
            pass
