"""
100% Pure-Python Native ShaderNodeGroup Engine for Universal Material Instancer.

Zero bundled .blend files, zero Asset Browser clutter, zero ShaderNodeCustomGroup:
- Shift+A -> 'Expose Parameter' spawns a clean native ShaderNodeGroup (show_options=False)
  that follows your mouse cursor smoothly until placed.
- Connect its 'Param' output to ANY shader socket (Base Color, Metallic, Roughness,
  IOR, Scale, etc.) -> automatically finalizes in-place into a dedicated, Tab-openable
  native ShaderNodeGroup with the exact typed output (Color / Value / Vector),
  auto-named from the socket, with clean Object Custom Properties created on all objects!
- Press Tab anytime to inspect or customize inside (Invert Color, Map Range, ColorRamp, etc.).
- Press F2 on the node (or click Rename in the N-Panel) to rename everywhere while
  preserving every object's existing per-object values.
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
    Creates a lightweight hidden pending ShaderNodeTree (used when spawned via
    Shift+A -> Expose Parameter before wiring to a socket). Has 1 universal
    'Param' output that auto-converts in-place to the exact typed 1-output
    NodeGroup the instant it is wired into any socket.
    """
    nt = bpy.data.node_groups.new(".Expose Parameter (Pending)", 'ShaderNodeTree')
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


def _iter_editable_shader_trees():
    """Yields all material and user shader node trees in the current blend file."""
    for mat in bpy.data.materials:
        if mat and mat.node_tree:
            yield mat.node_tree
    for ng in bpy.data.node_groups:
        if not ng or ng.type != 'SHADER':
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


def _finalize_pending_group_in_place(parent_tree, grp_node, context=None):
    """
    Finalizes a newly connected pending ShaderNodeGroup IN-PLACE:
    detects destination socket type (Color / Factor 0-1 / Float / Vector XYZ),
    swaps its node_tree to a clean dedicated Tab-openable ShaderNodeTree,
    auto-names it from the socket, and creates Object Custom Properties on all objects.
    """
    old_nt = grp_node.node_tree
    outgoing = []
    for out_sock in grp_node.outputs:
        for link in list(out_sock.links):
            if link.to_socket:
                outgoing.append(link.to_socket)

    target_sock = _get_first_exposable_target(grp_node)
    if target_sock is None:
        return False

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

    grp_node.node_tree = new_nt
    grp_node.label = param_name
    grp_node.width = 180
    grp_node.show_options = False

    out_name, _, _ = _socket_spec_for_param_type(param_type)
    new_out = grp_node.outputs.get(out_name) or (grp_node.outputs[0] if len(grp_node.outputs) > 0 else None)
    if new_out:
        for to_sock in outgoing:
            parent_tree.links.new(new_out, to_sock)

    # Clean up temporary hidden pending tree once no longer used
    if old_nt:
        old_meta = getattr(old_nt, "umi_param_meta", None)
        if old_meta and old_meta.is_pending_connect and old_nt.users == 0:
            try:
                bpy.data.node_groups.remove(old_nt)
            except (RuntimeError, ReferenceError):
                pass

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


def finalize_connected_pending_groups():
    """Finalizes any pending Expose Parameter NodeGroups that have just been connected."""
    if not hasattr(bpy, "data") or not hasattr(bpy.data, "materials"):
        return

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
            if meta and meta.is_pending_connect and _get_first_exposable_target(node) is not None:
                _finalize_pending_group_in_place(tree, node)


def sync_f2_label_renames():
    """
    Detects when a user renames a parameter ShaderNodeGroup using Blender's F2
    shortcut (which edits node.label) and syncs the internal Attribute node,
    NodeGroup datablock name, and Object Custom Properties across all objects
    while preserving existing per-object values.
    """
    if not hasattr(bpy, "data") or not hasattr(bpy.data, "materials"):
        return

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

            existing = {
                k.lower()
                for k in get_exposed_parameters_from_tree(tree).keys()
                if k.lower() != old_name.lower()
            }
            if new_label.lower() in existing:
                node.label = old_name
                continue

            for inner in nt.nodes:
                if inner.type == 'ATTRIBUTE' and getattr(inner, "attribute_type", "") == 'OBJECT':
                    if inner.attribute_name == old_name:
                        inner.attribute_name = new_label

            nt.name = new_label
            meta.param_name = new_label
            node.label = new_label

            for sibling in tree.nodes:
                if sibling.type == 'GROUP' and getattr(sibling, "node_tree", None) == nt:
                    sibling.label = new_label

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


def _has_pending_connected_or_renamed_groups():
    """Fast check inside depsgraph_update_post for newly wired pending groups or F2 renames."""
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


def _deferred_sync_groups():
    global _SYNC_TIMER_PENDING
    _SYNC_TIMER_PENDING = False
    finalize_connected_pending_groups()
    sync_f2_label_renames()
    return None


@bpy.app.handlers.persistent
def _on_depsgraph_update_post(scene, depsgraph=None):
    global _SYNC_TIMER_PENDING
    if not _SYNC_TIMER_PENDING and _has_pending_connected_or_renamed_groups():
        _SYNC_TIMER_PENDING = True
        bpy.app.timers.register(_deferred_sync_groups, first_interval=0.02)
