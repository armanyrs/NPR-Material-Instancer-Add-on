"""
Parameter Discovery, Creation, Live Rename, Syncing, and Cleanup Manager.
Works with 100% native Blender ShaderNodeGroup parameter nodes (wrapping
ShaderNodeAttribute Domain: OBJECT) as well as standalone OBJECT Attribute nodes.
"""
import bpy
from ..utils.node_helpers import get_attribute_output_socket
from ..properties.tracker_props import (
    get_tracked_keys,
    add_tracked_key,
    remove_tracked_key,
    get_material_param_registry,
    set_material_param_entry,
    remove_material_param_entry,
)

EXPOSABLE_SOCKET_TYPES = {'RGBA', 'VECTOR', 'VALUE', 'INT', 'BOOLEAN'}


def is_factor_socket(socket):
    """Returns True if a socket represents a 0.0-1.0 factor/slider."""
    if not socket:
        return False
    sock_cls = type(socket).__name__
    sock_name = getattr(socket, "name", "").lower()
    return (
        'Factor' in sock_cls
        or sock_name in ('alpha', 'roughness', 'metallic', 'fac', 'factor', 'weight')
    )


def get_socket_default_value(socket):
    """Extracts a JSON-serializable default value from a NodeSocket."""
    if hasattr(socket, "default_value"):
        val = socket.default_value
        if isinstance(val, bool):
            return float(val)
        if isinstance(val, (float, int)):
            return float(val)
        if hasattr(val, "__iter__"):
            return [float(v) for v in val]
    if socket.type == 'RGBA':
        return [1.0, 1.0, 1.0, 1.0]
    if socket.type == 'VECTOR':
        return [0.0, 0.0, 0.0]
    return 0.5


def infer_param_type_from_attribute_node(attr_node):
    """Infers ('RGBA', 'VECTOR', or 'VALUE') from an existing ShaderNodeAttribute node."""
    for out_id, ptype in (('Color', 'RGBA'), ('Vector', 'VECTOR'), ('Fac', 'VALUE')):
        sock = get_attribute_output_socket(attr_node, out_id)
        if sock and sock.is_linked:
            return ptype
    for out_id, ptype in (('Color', 'RGBA'), ('Vector', 'VECTOR'), ('Fac', 'VALUE')):
        sock = get_attribute_output_socket(attr_node, out_id)
        if sock and not sock.hide:
            return ptype
    return 'VALUE'


def _find_inner_object_attribute(group_nt):
    """Finds the primary OBJECT ShaderNodeAttribute inside a parameter NodeGroup tree."""
    if not group_nt or not hasattr(group_nt, "nodes"):
        return None
    for n in group_nt.nodes:
        if n.type == 'ATTRIBUTE' and getattr(n, "attribute_type", "") == 'OBJECT':
            return n
    return None


def _iter_parameter_nodes_recursive(node_tree, visited=None):
    """
    Yields (owner_tree, node, attr_name, label, param_type) for every native
    parameter ShaderNodeGroup or standalone OBJECT ShaderNodeAttribute
    in node_tree and nested user NodeGroups.
    """
    if not node_tree or not hasattr(node_tree, "nodes"):
        return
    if visited is None:
        visited = set()
    tree_ptr = node_tree.as_pointer()
    if tree_ptr in visited:
        return
    visited.add(tree_ptr)

    for node in node_tree.nodes:
        if node.type == 'GROUP' and getattr(node, "node_tree", None):
            sub_nt = node.node_tree
            meta = getattr(sub_nt, "umi_param_meta", None)
            if meta and meta.is_param_group:
                if meta.is_pending_connect:
                    continue
                inner_attr = _find_inner_object_attribute(sub_nt)
                attr_name = (
                    (inner_attr.attribute_name if inner_attr else "")
                    or meta.param_name
                    or ""
                ).strip()
                if attr_name:
                    ptype = meta.param_type or (
                        infer_param_type_from_attribute_node(inner_attr) if inner_attr else 'VALUE'
                    )
                    label = (node.label or attr_name).strip()
                    yield (node_tree, node, attr_name, label, ptype)
                continue

            # Regular user NodeGroup -> recurse inside it
            yield from _iter_parameter_nodes_recursive(sub_nt, visited)

        elif node.type == 'ATTRIBUTE' and getattr(node, "attribute_type", "") == 'OBJECT':
            attr_name = (getattr(node, "attribute_name", "") or "").strip()
            if attr_name:
                yield (
                    node_tree,
                    node,
                    attr_name,
                    (node.label or attr_name).strip(),
                    infer_param_type_from_attribute_node(node),
                )


def get_exposed_parameters_from_tree(node_tree):
    """
    Scans a shader node tree (including nested NodeGroups) for all exposed
    Material Parameters.
    """
    attributes = {}
    for owner_tree, node, attr_name, label, param_type in _iter_parameter_nodes_recursive(node_tree):
        if attr_name not in attributes:
            attributes[attr_name] = {
                "node": node,
                "owner_tree": owner_tree,
                "label": label,
                "param_type": param_type,
                "outputs": [sock.name for sock in node.outputs if sock.is_linked],
            }
    return attributes


def get_unique_param_name(node_tree, base_name):
    """Returns a non-colliding parameter name for node_tree (e.g. 'Base Color', 'Base Color 2')."""
    base = (base_name or "Parameter").strip()
    existing = {k.lower() for k in get_exposed_parameters_from_tree(node_tree).keys()}
    if base.lower() not in existing:
        return base
    idx = 2
    while f"{base} {idx}".lower() in existing:
        idx += 1
    return f"{base} {idx}"


def _tree_contains_subtree(root_tree, target_tree, visited=None):
    """Returns True if root_tree is target_tree or references it via a GROUP node."""
    if not root_tree or not target_tree:
        return False
    if root_tree == target_tree:
        return True
    if visited is None:
        visited = set()
    ptr = root_tree.as_pointer()
    if ptr in visited:
        return False
    visited.add(ptr)
    if not hasattr(root_tree, "nodes"):
        return False
    for node in root_tree.nodes:
        sub = getattr(node, "node_tree", None)
        if sub and _tree_contains_subtree(sub, target_tree, visited):
            return True
    return False


def find_materials_using_node_tree(node_tree):
    """Returns all bpy.data.materials whose shader graph uses node_tree (directly or via NodeGroup)."""
    if not node_tree:
        return []
    mats = []
    for mat in bpy.data.materials:
        if mat and mat.node_tree and _tree_contains_subtree(mat.node_tree, node_tree):
            mats.append(mat)
    return mats


def find_objects_using_node_tree(node_tree, context=None):
    """Returns a set of objects using any material backed by node_tree."""
    mats = set(find_materials_using_node_tree(node_tree))
    target_objs = set()

    for obj in bpy.data.objects:
        obj_mats = []
        if hasattr(obj, "material_slots"):
            obj_mats.extend(s.material for s in obj.material_slots if s.material)
        elif hasattr(obj, "data") and hasattr(obj.data, "materials"):
            obj_mats.extend(m for m in obj.data.materials if m)

        if any(m in mats for m in obj_mats):
            target_objs.add(obj)

    if context and getattr(context, "active_object", None):
        act = context.active_object
        act_mat = getattr(act, "active_material", None)
        if act_mat in mats or not target_objs:
            target_objs.add(act)

    return target_objs


def configure_custom_property_on_object(
    obj,
    prop_key,
    val,
    param_type=None,
    socket=None,
    is_factor=False,
    description="",
):
    """
    Sets an Object Custom Property and configures its Blender UI metadata
    (default value, subtype, slider limits), and records ownership in the
    object's hidden RNA tracker.
    """
    sock_type = param_type or (getattr(socket, "type", "") if socket else "")
    factor_flag = is_factor or is_factor_socket(socket)

    if sock_type == 'VECTOR':
        clean_val = (
            [float(v) for v in val[:3]]
            if isinstance(val, (list, tuple)) and len(val) >= 3
            else [0.0, 0.0, 0.0]
        )
    elif sock_type == 'RGBA':
        if isinstance(val, (list, tuple)) and len(val) == 4:
            clean_val = [float(v) for v in val]
        elif isinstance(val, (list, tuple)) and len(val) == 3:
            clean_val = [float(val[0]), float(val[1]), float(val[2]), 1.0]
        else:
            clean_val = [1.0, 1.0, 1.0, 1.0]
    else:
        clean_val = float(val) if isinstance(val, (int, float, bool)) else 0.5

    obj[prop_key] = clean_val
    add_tracked_key(obj, prop_key)

    try:
        ui = obj.id_properties_ui(prop_key)
        kwargs = {"default": clean_val}
        if description:
            kwargs["description"] = description

        if sock_type == 'VECTOR':
            kwargs["subtype"] = 'XYZ'
        elif sock_type == 'RGBA':
            kwargs["subtype"] = 'COLOR'
            kwargs["min"] = 0.0
            kwargs["max"] = 1.0
            kwargs["soft_min"] = 0.0
            kwargs["soft_max"] = 1.0
        elif factor_flag:
            kwargs["min"] = 0.0
            kwargs["max"] = 1.0
            kwargs["soft_min"] = 0.0
            kwargs["soft_max"] = 1.0
        else:
            kwargs["soft_min"] = 0.0
            kwargs["soft_max"] = max(10.0, abs(float(clean_val)) * 2.0)

        ui.update(**kwargs)
    except Exception:
        if "_RNA_UI" not in obj:
            obj["_RNA_UI"] = {}
        obj["_RNA_UI"][prop_key] = {
            "default": clean_val,
            "min": 0.0 if (sock_type == 'RGBA' or factor_flag) else None,
            "max": 1.0 if (sock_type == 'RGBA' or factor_flag) else None,
        }


def tag_refresh_after_property_change(target_objs, node_tree=None, context=None):
    """Forces Blender dependency graph, shader trees, and UI areas to refresh immediately."""
    for obj in target_objs:
        try:
            obj.update_tag(refresh={'DATA', 'OBJECT'})
        except TypeError:
            obj.update_tag()

    if node_tree:
        node_tree.update_tag()
        if hasattr(node_tree, "id_data") and node_tree.id_data:
            node_tree.id_data.update_tag()

    view_layer = getattr(context, "view_layer", None) if context else getattr(bpy.context, "view_layer", None)
    if view_layer:
        try:
            view_layer.update()
        except RuntimeError:
            pass

    wm = getattr(context, "window_manager", None) if context else getattr(bpy.context, "window_manager", None)
    if wm:
        for win in wm.windows:
            if win.screen:
                for area in win.screen.areas:
                    if area.type in ('VIEW_3D', 'NODE_EDITOR', 'PROPERTIES'):
                        area.tag_redraw()


def register_parameter_on_materials_and_objects(
    node_tree,
    param_name,
    param_type,
    default_val,
    socket=None,
    is_factor=False,
    context=None,
):
    """
    Records parameter defaults on every material using node_tree and initializes
    the custom property on every object using those materials.
    """
    factor_flag = is_factor or is_factor_socket(socket)

    for mat in find_materials_using_node_tree(node_tree):
        set_material_param_entry(
            mat,
            param_name=param_name,
            param_type=param_type,
            default_val=default_val,
            is_factor=factor_flag,
        )

    target_objs = find_objects_using_node_tree(node_tree, context=context)
    for obj in target_objs:
        configure_custom_property_on_object(
            obj=obj,
            prop_key=param_name,
            val=default_val,
            param_type=param_type,
            socket=socket,
            is_factor=factor_flag,
            description=f"Material Parameter: {param_name}",
        )

    tag_refresh_after_property_change(target_objs, node_tree=node_tree, context=context)
    return target_objs


def rename_parameter_across_materials_and_objects(
    node_tree,
    old_name,
    new_name,
    param_type,
    default_val,
    socket=None,
    is_factor=False,
    context=None,
):
    """
    Renames a parameter across all materials and objects using node_tree,
    preserving each object's existing per-object custom property value!
    """
    factor_flag = is_factor or is_factor_socket(socket)

    for mat in find_materials_using_node_tree(node_tree):
        old_meta = get_material_param_registry(mat).get(old_name)
        mat_default = old_meta.get("default", default_val) if old_meta else default_val
        remove_material_param_entry(mat, old_name)
        set_material_param_entry(
            mat,
            param_name=new_name,
            param_type=param_type,
            default_val=mat_default,
            is_factor=factor_flag,
        )

    target_objs = find_objects_using_node_tree(node_tree, context=context)
    for obj in target_objs:
        val = default_val
        if old_name in obj:
            raw = obj[old_name]
            if hasattr(raw, "to_list"):
                val = raw.to_list()
            elif hasattr(raw, "__iter__") and not isinstance(raw, str):
                val = list(raw)
            else:
                val = raw
            if not object_has_active_attribute(obj, old_name):
                _delete_custom_property(obj, old_name)

        configure_custom_property_on_object(
            obj=obj,
            prop_key=new_name,
            val=val,
            param_type=param_type,
            socket=socket,
            is_factor=factor_flag,
            description=f"Material Parameter: {new_name}",
        )

    tag_refresh_after_property_change(target_objs, node_tree=node_tree, context=context)
    return target_objs


def rename_parameter_in_tree_and_objects(node_tree, old_name, new_name, context=None):
    """
    Renames an exposed parameter everywhere: NodeGroup label, NodeGroup datablock name,
    internal ShaderNodeAttribute.attribute_name, Material registry, and all Object
    Custom Properties (preserving per-object values).
    """
    old_clean = (old_name or "").strip()
    new_clean = (new_name or "").strip()
    if not node_tree or not old_clean or not new_clean:
        return False, "Invalid parameter name."
    if old_clean == new_clean:
        return True, "Name unchanged."

    existing = {k.lower() for k in get_exposed_parameters_from_tree(node_tree).keys() if k.lower() != old_clean.lower()}
    if new_clean.lower() in existing:
        return False, f"Parameter '{new_clean}' already exists in this material."

    matches = [
        (owner_tree, node, param_type)
        for owner_tree, node, attr_name, _, param_type in _iter_parameter_nodes_recursive(node_tree)
        if attr_name == old_clean
    ]
    if not matches:
        return False, f"Parameter '{old_clean}' not found."

    param_type = matches[0][2]
    is_factor = False

    for _, node, _ in matches:
        if node.type == 'GROUP' and getattr(node, "node_tree", None):
            sub_nt = node.node_tree
            for inner in sub_nt.nodes:
                if inner.type == 'ATTRIBUTE' and getattr(inner, "attribute_type", "") == 'OBJECT':
                    if inner.attribute_name == old_clean:
                        inner.attribute_name = new_clean
            sub_nt.name = new_clean
            node.label = new_clean
            meta = getattr(sub_nt, "umi_param_meta", None)
            if meta:
                meta.param_name = new_clean
                param_type = meta.param_type or param_type
                is_factor = bool(meta.is_factor)
        elif node.type == 'ATTRIBUTE':
            node.attribute_name = new_clean
            node.label = new_clean

    default_val = [0.8, 0.8, 0.8, 1.0] if param_type == 'RGBA' else ([0.0, 0.0, 0.0] if param_type == 'VECTOR' else 0.5)
    rename_parameter_across_materials_and_objects(
        node_tree=node_tree,
        old_name=old_clean,
        new_name=new_clean,
        param_type=param_type,
        default_val=default_val,
        is_factor=is_factor,
        context=context,
    )
    return True, f"Renamed '{old_clean}' to '{new_clean}'."


def sync_missing_parameters_on_object(obj, mat, context=None, only_key=None):
    """
    Initializes any exposed parameters from mat that are missing on obj,
    using saved Material registry defaults or inferred defaults.
    Returns the number of synced parameters.
    """
    if not obj or not mat or not mat.node_tree:
        return 0

    exposed = get_exposed_parameters_from_tree(mat.node_tree)
    registry = get_material_param_registry(mat)
    synced = 0

    for attr_name, info in exposed.items():
        if only_key and attr_name != only_key:
            continue
        if attr_name in obj:
            add_tracked_key(obj, attr_name)
            continue

        meta = registry.get(attr_name, {})
        param_type = meta.get("type") or info.get("param_type", "VALUE")
        is_factor = meta.get("is_factor", False)

        if "default" in meta:
            default_val = meta["default"]
        elif param_type == 'RGBA':
            default_val = [0.8, 0.8, 0.8, 1.0]
        elif param_type == 'VECTOR':
            default_val = [0.0, 0.0, 0.0]
        else:
            default_val = 0.5

        configure_custom_property_on_object(
            obj=obj,
            prop_key=attr_name,
            val=default_val,
            param_type=param_type,
            is_factor=is_factor,
            description=f"Material Parameter: {info.get('label', attr_name)}",
        )
        synced += 1

    if synced > 0:
        tag_refresh_after_property_change([obj], node_tree=mat.node_tree, context=context)
    return synced


def unexpose_parameter(node_tree, prop_key):
    """
    Removes all exposed parameter nodes (native parameter ShaderNodeGroup or
    standalone OBJECT ShaderNodeAttribute) with prop_key from node_tree,
    cleans up orphan parameter NodeGroup datablocks, and removes its registry entry.
    """
    if not node_tree or not hasattr(node_tree, "nodes"):
        return False, "Node tree is None."

    to_remove = [
        (owner_tree, node)
        for owner_tree, node, attr_name, _, _ in _iter_parameter_nodes_recursive(node_tree)
        if attr_name == prop_key
    ]
    orphan_trees = []
    for owner_tree, node in to_remove:
        if node.type == 'GROUP' and getattr(node, "node_tree", None):
            sub_nt = node.node_tree
            meta = getattr(sub_nt, "umi_param_meta", None)
            if meta and meta.is_param_group:
                orphan_trees.append(sub_nt)
        owner_tree.nodes.remove(node)

    for nt in orphan_trees:
        try:
            if nt.users == 0:
                bpy.data.node_groups.remove(nt)
        except (RuntimeError, ReferenceError):
            pass

    for mat in find_materials_using_node_tree(node_tree):
        remove_material_param_entry(mat, prop_key)

    if to_remove:
        return True, f"Removed {len(to_remove)} exposed parameter node(s) for '{prop_key}'"
    return False, f"Parameter node for '{prop_key}' not found."


def object_has_active_attribute(obj, prop_key):
    """Checks if any material currently assigned to obj uses an active parameter named prop_key."""
    materials = []
    if hasattr(obj, "material_slots"):
        materials.extend(s.material for s in obj.material_slots if s.material)
    elif hasattr(obj, "data") and hasattr(obj.data, "materials"):
        materials.extend(m for m in obj.data.materials if m)

    for mat in materials:
        if mat and mat.node_tree:
            for _, _, attr_name, _, _ in _iter_parameter_nodes_recursive(mat.node_tree):
                if attr_name == prop_key:
                    return True
    return False


def get_unused_tracked_keys(obj):
    """
    Returns custom property keys on obj that were created by Material Instancer
    (tracked via hidden RNA tracker, or legacy 'mi_*' keys) and are no longer
    used by any assigned shader node.
    """
    if not obj:
        return []
    candidates = list(get_tracked_keys(obj))
    for k in obj.keys():
        if k.startswith("mi_") and k not in candidates:
            candidates.append(k)

    return [
        key for key in candidates
        if key in obj and not object_has_active_attribute(obj, key)
    ]


def _delete_custom_property(obj, key):
    """Deletes a custom property key and its RNA UI/tracker metadata from obj."""
    removed = False
    if key in obj:
        try:
            del obj[key]
            removed = True
        except (KeyError, RuntimeError):
            pass
    if "_RNA_UI" in obj and key in obj["_RNA_UI"]:
        try:
            del obj["_RNA_UI"][key]
        except (KeyError, RuntimeError):
            pass
    remove_tracked_key(obj, key)
    return removed


def cleanup_custom_property_from_objects(node_tree, prop_key, context=None):
    """
    Removes custom property `prop_key` from all objects in bpy.data.objects
    that no longer have any active material requiring it.
    """
    cleaned_count = 0
    for obj in bpy.data.objects:
        if prop_key in obj and not object_has_active_attribute(obj, prop_key):
            if _delete_custom_property(obj, prop_key):
                cleaned_count += 1
        elif prop_key in get_tracked_keys(obj) and not object_has_active_attribute(obj, prop_key):
            remove_tracked_key(obj, prop_key)

    tag_refresh_after_property_change([], node_tree=node_tree, context=context)
    return cleaned_count


def purge_all_unused_properties(context=None):
    """
    Purges all Material Instancer tracked properties (and legacy mi_* keys)
    across all objects that are not actively used by any assigned shader node.
    Unrelated user custom properties are never touched.
    """
    cleaned_total = 0
    for obj in bpy.data.objects:
        for key in get_unused_tracked_keys(obj):
            if _delete_custom_property(obj, key):
                cleaned_total += 1
        for key in list(get_tracked_keys(obj)):
            if key not in obj and not object_has_active_attribute(obj, key):
                remove_tracked_key(obj, key)

    tag_refresh_after_property_change([], node_tree=None, context=context)
    return cleaned_total
