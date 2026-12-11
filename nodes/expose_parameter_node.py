"""
100% Native ShaderNodeGroup Engine for Universal Material Instancer.

How it works:
- Uses ONLY native Blender ShaderNodeGroup nodes (no ShaderNodeCustomGroup!).
- Same clean native green Node Group appearance while dragging AND after dropping.
- Fully transparent & customizable: press Tab (or click the top-right Node Group icon)
  to inspect the native Attribute (Object) -> Group Output inside and add any custom
  Math / ColorRamp / Map Range nodes freely!
- 100% portable: .blend files render identically even without this add-on installed.
- Dragging a wire from ANY shader socket -> type 'expo' -> shows 1 clean entry
  ('Expose Parameter -> Param'), glides smoothly with mouse cursor until placed,
  then finalizes in-place into a dedicated typed Node Group (Color / Value / Vector),
  auto-named from the socket, with clean Object Custom Properties created automatically!
- Pressing F2 on the Node Group (or using the Rename button in the N-Panel) live-renames
  the Node Group, internal Attribute node, and Object Custom Properties across all objects
  while preserving every object's existing values.
"""
import bpy
from ..utils.compatibility import add_group_output_socket
from ..utils.node_helpers import get_attribute_output_socket
from ..core.parameter_manager import (
    EXPOSABLE_SOCKET_TYPES,
    is_factor_socket,
    get_socket_default_value,
    get_exposed_parameters_from_tree,
    get_unique_param_name,
    register_parameter_on_materials_and_objects,
    rename_parameter_across_materials_and_objects,
)

# Public asset-marked template ShaderNodeGroup name for Link-Drag Search
TEMPLATE_GROUP_NAME = "Expose Parameter"

_WATCH_TIMER_PENDING = False
_WATCH_START_OP_PTR = None
_WATCH_START_OP_COUNT = 0
_SYNC_TIMER_PENDING = False


def _clean_socket_name(sock_name, node):
    """Generates a clean default parameter name from a destination socket and its node."""
    if not sock_name:
        return (node.label or node.name).strip()

    s = sock_name.strip()
    generic = {'Color', 'Fac', 'Factor', 'Value', 'Vector'}

    if node.label and node.label.strip():
        if s in generic:
            return node.label.strip()
        return f"{node.label.strip()} {s}"

    if s not in generic:
        return s

    node_type_clean = (
        node.type.replace('TEX_', '')
        .replace('BSDF_', '')
        .replace('_', ' ')
        .title()
    )
    return f"{node_type_clean} {s}"


def _get_group_output_names(nt):
    """Returns list of output socket names on a ShaderNodeTree across Blender 3.6/4.x/5.x."""
    if hasattr(nt, "interface"):
        return [
            item.name for item in nt.interface.items_tree
            if getattr(item, "item_type", "") == 'SOCKET' and getattr(item, "in_out", "") == 'OUTPUT'
        ]
    return [sock.name for sock in nt.outputs]


def _clear_group_outputs(nt):
    if hasattr(nt, "interface"):
        nt.interface.clear()
    else:
        nt.outputs.clear()


def _socket_spec_for_param_type(param_type):
    """Returns (output_socket_name, socket_bl_idname, attr_output_identifier) for param_type."""
    if param_type == 'RGBA':
        return "Color", "NodeSocketColor", "Color"
    if param_type == 'VECTOR':
        return "Vector", "NodeSocketVector", "Vector"
    return "Value", "NodeSocketFloat", "Fac"


def create_native_param_node_tree(param_name, param_type, is_factor=False):
    """
    Creates a clean, native, Tab-openable ShaderNodeTree containing:
        ShaderNodeAttribute (Object: param_name) -> NodeGroupOutput (Color / Value / Vector)
    """
    out_name, sock_type, attr_out_id = _socket_spec_for_param_type(param_type)

    nt = bpy.data.node_groups.new(param_name, 'ShaderNodeTree')
    add_group_output_socket(nt, out_name, sock_type)

    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_type = 'OBJECT'
    attr.attribute_name = param_name
    attr.location = (-220, 0)

    out = nt.nodes.new('NodeGroupOutput')
    out.location = (100, 0)

    src_sock = get_attribute_output_socket(attr, attr_out_id)
    if src_sock and out_name in out.inputs:
        nt.links.new(src_sock, out.inputs[out_name])

    if hasattr(nt, "default_group_node_width"):
        nt.default_group_node_width = 180

    meta = getattr(nt, "umi_param_meta", None)
    if meta:
        meta.is_param_group = True
        meta.is_pending_connect = False
        meta.param_name = param_name
        meta.param_type = param_type
        meta.is_factor = bool(is_factor)

    return nt


def create_pending_param_node_tree():
    """
    Creates an unlinked native ShaderNodeTree (used when spawned via Shift+A before
    connecting to a socket). Has 1 universal 'Param' output; auto-converts to the exact
    typed 1-output group the moment it is connected to any socket!
    """
    nt = bpy.data.node_groups.new("Expose Parameter (Unlinked)", 'ShaderNodeTree')
    add_group_output_socket(nt, "Param", 'NodeSocketFloat')

    attr = nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_type = 'OBJECT'
    attr.attribute_name = ""
    attr.location = (-220, 0)

    out = nt.nodes.new('NodeGroupOutput')
    out.location = (100, 0)

    fac_sock = get_attribute_output_socket(attr, 'Fac')
    if fac_sock and 'Param' in out.inputs:
        nt.links.new(fac_sock, out.inputs['Param'])

    if hasattr(nt, "default_group_node_width"):
        nt.default_group_node_width = 180

    meta = getattr(nt, "umi_param_meta", None)
    if meta:
        meta.is_param_group = True
        meta.is_pending_connect = True
        meta.param_name = ""
        meta.param_type = "VALUE"
        meta.is_factor = False

    return nt


def ensure_link_drag_template_group():
    """
    Ensures a public ShaderNodeGroup named 'Expose Parameter' with ONE single
    universal output socket ('Param') exists in bpy.data.node_groups and is
    marked as an asset via asset_mark() so Blender's Link-Drag Search shows
    ONLY ONE entry ('Expose Parameter -> Param') when dragging from ANY socket.
    """
    if not hasattr(bpy, "data") or not hasattr(bpy.data, "node_groups"):
        return None

    nt = bpy.data.node_groups.get(TEMPLATE_GROUP_NAME)
    needs_rebuild = False

    if nt is None or nt.type != 'SHADER':
        nt = bpy.data.node_groups.new(TEMPLATE_GROUP_NAME, 'ShaderNodeTree')
        needs_rebuild = True
    elif _get_group_output_names(nt) != ["Param"]:
        _clear_group_outputs(nt)
        nt.nodes.clear()
        needs_rebuild = True

    if needs_rebuild:
        add_group_output_socket(nt, "Param", 'NodeSocketFloat')

        attr = nt.nodes.new('ShaderNodeAttribute')
        attr.attribute_type = 'OBJECT'
        attr.attribute_name = ""
        attr.location = (-220, 0)

        out = nt.nodes.new('NodeGroupOutput')
        out.location = (100, 0)

        fac_sock = get_attribute_output_socket(attr, 'Fac')
        if fac_sock and 'Param' in out.inputs:
            nt.links.new(fac_sock, out.inputs['Param'])

    nt.use_fake_user = True
    if hasattr(nt, "default_group_node_width"):
        nt.default_group_node_width = 180

    if hasattr(nt, "asset_mark"):
        if needs_rebuild or getattr(nt, "asset_data", None) is None:
            try:
                if getattr(nt, "asset_data", None) is not None and hasattr(nt, "asset_clear"):
                    nt.asset_clear()
                nt.asset_mark()
            except Exception:
                pass
        if getattr(nt, "asset_data", None) is not None:
            nt.asset_data.description = "Expose any shader socket as a per-object Material Parameter"

    return nt


def _iter_editable_shader_trees():
    """Yields all material and user shader node trees in the current blend file."""
    for mat in bpy.data.materials:
        if mat and mat.node_tree:
            yield mat.node_tree
    for ng in bpy.data.node_groups:
        if not ng or ng.type != 'SHADER':
            continue
        if ng.name == TEMPLATE_GROUP_NAME:
            continue
        meta = getattr(ng, "umi_param_meta", None)
        if meta and meta.is_param_group:
            continue
        yield ng


def _get_first_exposable_target(grp_node):
    """Returns the first connected exposable destination NodeSocket from grp_node."""
    for out_sock in grp_node.outputs:
        if out_sock.is_linked:
            for link in out_sock.links:
                if link.to_socket and getattr(link.to_socket, "type", "") in EXPOSABLE_SOCKET_TYPES:
                    return link.to_socket
    return None


def _finalize_group_node_in_place(parent_tree, grp_node, context=None):
    """
    Finalizes a dropped template or pending ShaderNodeGroup IN-PLACE (keeping the
    exact same native ShaderNodeGroup node — zero visual jump!):
    - If connected to a socket: assigns a dedicated typed native ShaderNodeTree
      (Color / Value / Vector), auto-names from destination socket, reconnects cleanly,
      and creates the Object Custom Property across all objects using this material.
    - If NOT connected yet (e.g. dropped via Shift+A without dragging): assigns a
      pending native ShaderNodeTree that auto-finalizes the instant it gets connected.
    """
    old_nt = grp_node.node_tree
    outgoing = []
    for out_sock in grp_node.outputs:
        for link in list(out_sock.links):
            if link.to_socket:
                outgoing.append(link.to_socket)

    target_sock = _get_first_exposable_target(grp_node)

    if target_sock is None:
        # Placed unlinked (e.g. via Shift+A -> Expose Parameter) -> keep as pending native group
        if not (old_nt and getattr(old_nt, "umi_param_meta", None) and old_nt.umi_param_meta.is_pending_connect):
            grp_node.node_tree = create_pending_param_node_tree()
            grp_node.label = "Expose Parameter"
            grp_node.width = 180
        return False

    # Connected to a destination socket -> auto-detect type, factor, default value & clean name!
    stype = getattr(target_sock, "type", "VALUE")
    if stype == 'RGBA':
        param_type = 'RGBA'
        factor_flag = False
    elif stype == 'VECTOR':
        param_type = 'VECTOR'
        factor_flag = False
    else:
        param_type = 'VALUE'
        factor_flag = is_factor_socket(target_sock)

    default_val = get_socket_default_value(target_sock)
    suggested = _clean_socket_name(target_sock.name, target_sock.node)
    param_name = get_unique_param_name(parent_tree, suggested)

    new_nt = create_native_param_node_tree(param_name, param_type, is_factor=factor_flag)

    # Swap node_tree in-place on the SAME native ShaderNodeGroup node!
    grp_node.node_tree = new_nt
    grp_node.label = param_name
    grp_node.width = 180

    # Reconnect all outgoing links onto the new typed output socket
    out_name, _, _ = _socket_spec_for_param_type(param_type)
    new_out = grp_node.outputs.get(out_name) or (grp_node.outputs[0] if len(grp_node.outputs) > 0 else None)
    if new_out:
        for to_sock in outgoing:
            parent_tree.links.new(new_out, to_sock)

    # Clean up temporary pending node tree if unused
    if old_nt and old_nt.name != TEMPLATE_GROUP_NAME:
        old_meta = getattr(old_nt, "umi_param_meta", None)
        if old_meta and old_meta.is_pending_connect and old_nt.users == 0:
            try:
                bpy.data.node_groups.remove(old_nt)
            except (RuntimeError, ReferenceError):
                pass

    # Register default on Material & create clean Object Custom Property on all objects
    register_parameter_on_materials_and_objects(
        node_tree=parent_tree,
        param_name=param_name,
        param_type=param_type,
        default_val=default_val,
        socket=target_sock,
        is_factor=factor_flag,
        context=context,
    )
    return True


def convert_template_group_nodes():
    """
    Finalizes any dropped 'Expose Parameter' template ShaderNodeGroup nodes (and any
    pending unlinked parameter groups that have just been connected) IN-PLACE into
    dedicated native typed ShaderNodeGroups.
    """
    global _WATCH_TIMER_PENDING
    _WATCH_TIMER_PENDING = False

    if not hasattr(bpy, "data") or not hasattr(bpy.data, "materials"):
        return None

    for tree in list(_iter_editable_shader_trees()):
        if not hasattr(tree, "nodes"):
            continue

        for node in list(tree.nodes):
            if node.type != 'GROUP':
                continue
            nt = getattr(node, "node_tree", None)
            if not nt:
                continue

            if nt.name == TEMPLATE_GROUP_NAME:
                _finalize_group_node_in_place(tree, node)
            else:
                meta = getattr(nt, "umi_param_meta", None)
                if meta and meta.is_pending_connect and _get_first_exposable_target(node) is not None:
                    _finalize_group_node_in_place(tree, node)

    return None


def sync_f2_label_renames():
    """
    Detects when a user renames a parameter ShaderNodeGroup using Blender's standard F2
    shortcut (which edits node.label) and seamlessly syncs the internal Attribute node,
    NodeGroup datablock name, and Object Custom Properties across all objects while
    preserving existing per-object values!
    """
    global _SYNC_TIMER_PENDING
    _SYNC_TIMER_PENDING = False

    if not hasattr(bpy, "data") or not hasattr(bpy.data, "materials"):
        return None

    for tree in list(_iter_editable_shader_trees()):
        if not hasattr(tree, "nodes"):
            continue

        for node in list(tree.nodes):
            if node.type != 'GROUP':
                continue
            nt = getattr(node, "node_tree", None)
            if not nt:
                continue
            meta = getattr(nt, "umi_param_meta", None)
            if not meta or not meta.is_param_group or meta.is_pending_connect:
                continue

            old_name = (meta.param_name or "").strip()
            new_label = (node.label or "").strip()
            if not old_name or not new_label or new_label == old_name:
                continue

            # Check for duplicate name in the same tree
            existing = {k.lower() for k in get_exposed_parameters_from_tree(tree).keys() if k.lower() != old_name.lower()}
            if new_label.lower() in existing:
                # Revert label to avoid clobbering another parameter
                node.label = old_name
                continue

            # Update internal Attribute node(s), group name, and metadata
            for inner in nt.nodes:
                if inner.type == 'ATTRIBUTE' and getattr(inner, "attribute_type", "") == 'OBJECT':
                    if inner.attribute_name == old_name:
                        inner.attribute_name = new_label

            nt.name = new_label
            meta.param_name = new_label
            node.label = new_label

            # Also update any other group nodes referencing this exact same node_tree
            for sibling in tree.nodes:
                if sibling.type == 'GROUP' and getattr(sibling, "node_tree", None) == nt:
                    sibling.label = new_label

            # Determine default fallback
            ptype = meta.param_type or 'VALUE'
            default_val = [0.8, 0.8, 0.8, 1.0] if ptype == 'RGBA' else ([0.0, 0.0, 0.0] if ptype == 'VECTOR' else 0.5)

            rename_parameter_across_materials_and_objects(
                node_tree=tree,
                old_name=old_name,
                new_name=new_label,
                param_type=ptype,
                default_val=default_val,
                is_factor=meta.is_factor,
            )

    return None


def _has_pending_template_nodes():
    """Returns True if any template group node is currently waiting to be finalized."""
    if not hasattr(bpy, "data") or not hasattr(bpy.data, "node_groups"):
        return False
    for tree in _iter_editable_shader_trees():
        if hasattr(tree, "nodes"):
            for n in tree.nodes:
                if n.type != 'GROUP':
                    continue
                nt = getattr(n, "node_tree", None)
                if not nt:
                    continue
                if nt.name == TEMPLATE_GROUP_NAME:
                    return True
    return False


def _has_pending_connected_or_renamed_groups():
    """Returns True if any pending unlinked group was just wired OR any param group was F2-renamed."""
    if not hasattr(bpy, "data") or not hasattr(bpy.data, "materials"):
        return False
    for tree in _iter_editable_shader_trees():
        if not hasattr(tree, "nodes"):
            continue
        for n in tree.nodes:
            if n.type != 'GROUP':
                continue
            nt = getattr(n, "node_tree", None)
            if not nt:
                continue
            meta = getattr(nt, "umi_param_meta", None)
            if not meta or not meta.is_param_group:
                continue
            if meta.is_pending_connect and _get_first_exposable_target(n) is not None:
                return True
            if not meta.is_pending_connect:
                old_name = (meta.param_name or "").strip()
                new_label = (n.label or "").strip()
                if old_name and new_label and new_label != old_name:
                    return True
    return False


def _get_wm_op_signature():
    """Returns (last_operator_pointer, operator_count) to detect when modal translate finishes."""
    wm = getattr(bpy.context, "window_manager", None)
    if not wm or not hasattr(wm, "operators"):
        return None, 0
    ops = wm.operators
    count = len(ops)
    last_ptr = ops[-1].as_pointer() if count > 0 else None
    return last_ptr, count


def _watch_template_drop_and_convert():
    """
    Waits until Blender's modal NODE_OT_translate_attach_remove_on_cancel finishes
    (so the node glides smoothly with the user's mouse cursor until they click to place it!),
    then immediately finalizes the placed native ShaderNodeGroup in-place.
    """
    global _WATCH_TIMER_PENDING

    if not _has_pending_template_nodes():
        _WATCH_TIMER_PENDING = False
        return None

    if getattr(bpy.app, "background", False):
        convert_template_group_nodes()
        return None

    cur_ptr, cur_count = _get_wm_op_signature()
    if cur_ptr != _WATCH_START_OP_PTR or cur_count != _WATCH_START_OP_COUNT:
        convert_template_group_nodes()
        return None

    return 0.03


def _deferred_sync_groups():
    """Handles both newly connected pending groups and F2 label renames."""
    convert_template_group_nodes()
    sync_f2_label_renames()
    return None


@bpy.app.handlers.persistent
def _on_depsgraph_update_post(scene, depsgraph=None):
    global _WATCH_TIMER_PENDING, _WATCH_START_OP_PTR, _WATCH_START_OP_COUNT, _SYNC_TIMER_PENDING

    if not _WATCH_TIMER_PENDING and _has_pending_template_nodes():
        _WATCH_TIMER_PENDING = True
        _WATCH_START_OP_PTR, _WATCH_START_OP_COUNT = _get_wm_op_signature()
        bpy.app.timers.register(_watch_template_drop_and_convert, first_interval=0.03)

    if not _SYNC_TIMER_PENDING and _has_pending_connected_or_renamed_groups():
        _SYNC_TIMER_PENDING = True
        bpy.app.timers.register(_deferred_sync_groups, first_interval=0.02)


@bpy.app.handlers.persistent
def _on_load_post(_dummy=None):
    bpy.app.timers.register(_ensure_template_timer, first_interval=0.1)


def _ensure_template_timer():
    try:
        ensure_link_drag_template_group()
    except Exception:
        pass
    return None
