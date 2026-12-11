"""Property definitions for Universal Material Instancer."""
import bpy
from .tracker_props import (
    UMI_ObjectTracker,
    UMI_MaterialRegistry,
    UMI_ParamGroupMeta,
)

classes = (
    UMI_ObjectTracker,
    UMI_MaterialRegistry,
    UMI_ParamGroupMeta,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Object.umi_tracker = bpy.props.PointerProperty(type=UMI_ObjectTracker)
    bpy.types.Material.umi_registry = bpy.props.PointerProperty(type=UMI_MaterialRegistry)
    bpy.types.NodeTree.umi_param_meta = bpy.props.PointerProperty(type=UMI_ParamGroupMeta)


def unregister():
    for owner, attr in (
        (bpy.types.NodeTree, "umi_param_meta"),
        (bpy.types.Material, "umi_registry"),
        (bpy.types.Object, "umi_tracker"),
    ):
        if hasattr(owner, attr):
            try:
                delattr(owner, attr)
            except (RuntimeError, AttributeError):
                pass
    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except (RuntimeError, ValueError):
            pass
