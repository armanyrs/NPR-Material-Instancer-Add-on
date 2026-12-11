"""
Hidden RNA PropertyGroups for tracking Material Instancer owned properties,
storing Material parameter default metadata, and tagging native ShaderNodeGroup
parameter trees without polluting Blender's Custom Properties UI.
"""
import json
import bpy


class UMI_ObjectTracker(bpy.types.PropertyGroup):
    """Stores a JSON list of custom property keys created by Material Instancer on this object."""
    tracked_keys_json: bpy.props.StringProperty(
        name="Tracked Keys JSON",
        default="[]",
        options={'HIDDEN'},
    )


class UMI_MaterialRegistry(bpy.types.PropertyGroup):
    """Stores a JSON dict of exposed parameter defaults/types on this material for object syncing."""
    params_json: bpy.props.StringProperty(
        name="Material Params JSON",
        default="{}",
        options={'HIDDEN'},
    )


class UMI_ParamGroupMeta(bpy.types.PropertyGroup):
    """Hidden metadata attached to native ShaderNodeGroup trees created by Material Instancer."""
    is_param_group: bpy.props.BoolProperty(default=False, options={'HIDDEN'})
    is_pending_connect: bpy.props.BoolProperty(default=False, options={'HIDDEN'})
    param_name: bpy.props.StringProperty(default="", options={'HIDDEN'})
    param_type: bpy.props.StringProperty(default="VALUE", options={'HIDDEN'})
    is_factor: bpy.props.BoolProperty(default=False, options={'HIDDEN'})


def get_tracked_keys(obj):
    """Returns the list of custom property keys tracked on obj."""
    tracker = getattr(obj, "umi_tracker", None)
    if not tracker:
        return []
    try:
        data = json.loads(tracker.tracked_keys_json or "[]")
        if isinstance(data, list):
            return [str(k) for k in data]
    except (ValueError, TypeError):
        pass
    return []


def set_tracked_keys(obj, keys):
    """Persists deduplicated tracked keys on obj."""
    tracker = getattr(obj, "umi_tracker", None)
    if not tracker:
        return
    unique = list(dict.fromkeys(str(k) for k in keys if k))
    tracker.tracked_keys_json = json.dumps(unique)


def add_tracked_key(obj, key):
    """Marks a custom property key as managed by Material Instancer on obj."""
    keys = get_tracked_keys(obj)
    if key not in keys:
        keys.append(key)
        set_tracked_keys(obj, keys)


def remove_tracked_key(obj, key):
    """Removes a custom property key from obj's tracker."""
    keys = get_tracked_keys(obj)
    if key in keys:
        keys = [k for k in keys if k != key]
        set_tracked_keys(obj, keys)


def get_material_param_registry(mat):
    """Returns dict mapping param_name -> metadata dict for a Material."""
    reg = getattr(mat, "umi_registry", None)
    if not reg:
        return {}
    try:
        data = json.loads(reg.params_json or "{}")
        if isinstance(data, dict):
            return data
    except (ValueError, TypeError):
        pass
    return {}


def set_material_param_entry(mat, param_name, param_type, default_val, is_factor=False):
    """Stores default value & type metadata for param_name on mat."""
    if not mat or not hasattr(mat, "umi_registry"):
        return
    data = get_material_param_registry(mat)
    data[param_name] = {
        "type": param_type,
        "default": default_val,
        "is_factor": bool(is_factor),
    }
    mat.umi_registry.params_json = json.dumps(data)


def remove_material_param_entry(mat, param_name):
    """Removes param_name metadata from mat."""
    if not mat or not hasattr(mat, "umi_registry"):
        return
    data = get_material_param_registry(mat)
    if param_name in data:
        del data[param_name]
        mat.umi_registry.params_json = json.dumps(data)
