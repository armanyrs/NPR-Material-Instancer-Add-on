"""
Utility functions for querying, creating, and connecting Shader Nodes cleanly.
Adheres strictly to the rule: Query by node.type instead of localized names.
"""
import bpy

PARAMETER_NODE_COLOR = (0.14, 0.36, 0.30)


def find_nodes_by_type(node_tree, node_type):
    """Returns a list of all nodes matching the given node_type string."""
    if not node_tree or not hasattr(node_tree, "nodes"):
        return []
    return [n for n in node_tree.nodes if n.type == node_type]


def find_node_by_type(node_tree, node_type):
    """Returns the first node matching node_type, or None if not found."""
    nodes = find_nodes_by_type(node_tree, node_type)
    return nodes[0] if nodes else None


def find_attribute_node_by_name(node_tree, attribute_name):
    """Finds a ShaderNodeAttribute node configured with a specific attribute_name."""
    if not node_tree or not hasattr(node_tree, "nodes"):
        return None
    for node in node_tree.nodes:
        if node.type == 'ATTRIBUTE' and getattr(node, "attribute_name", "") == attribute_name:
            return node
    return None


def get_attribute_output_socket(attr_node, identifier):
    """Finds an output socket on ShaderNodeAttribute by identifier (cross-version & locale safe)."""
    for out_sock in attr_node.outputs:
        if out_sock.identifier == identifier:
            return out_sock
    return attr_node.outputs.get(identifier)


def style_parameter_attribute_node(attr_node, param_type=None):
    """
    Applies clean Unreal-style visual styling to a ShaderNodeAttribute node:
    distinct header color, readable width, and hides irrelevant output sockets.
    """
    attr_node.use_custom_color = True
    attr_node.color = PARAMETER_NODE_COLOR
    attr_node.width = 180

    if not param_type:
        return

    keep_id = 'Fac'
    if param_type == 'RGBA':
        keep_id = 'Color'
    elif param_type == 'VECTOR':
        keep_id = 'Vector'

    for out_sock in attr_node.outputs:
        out_sock.hide = (out_sock.identifier != keep_id)


def create_attribute_node(
    nodes,
    attribute_name,
    attribute_type='OBJECT',
    location=(0, 0),
    label=None,
    param_type=None,
):
    """
    Creates and configures a styled ShaderNodeAttribute node.

    Args:
        nodes: bpy.types.Nodes collection
        attribute_name: Custom property name to read from Object
        attribute_type: 'OBJECT', 'GEOMETRY', or 'INSTANCER'
        location: (x, y) tuple for node placement
        label: Human-readable label for the node
        param_type: Optional socket type ('RGBA', 'VECTOR', 'VALUE', 'INT', 'BOOLEAN')
    """
    attr_node = nodes.new('ShaderNodeAttribute')
    attr_node.attribute_type = attribute_type
    attr_node.attribute_name = attribute_name
    attr_node.location = location
    attr_node.label = label if label else attribute_name
    style_parameter_attribute_node(attr_node, param_type=param_type)
    return attr_node


def safe_link(links, from_socket, to_socket):
    """Safely links two sockets if both are valid and not None."""
    if from_socket and to_socket:
        return links.new(from_socket, to_socket)
    return None


def organize_into_frame(node_tree, label, nodes_list, location=(0, 0), color=None):
    """Creates a frame node grouping a set of nodes visually for clean graphs."""
    frame = node_tree.nodes.new('NodeFrame')
    frame.label = label
    frame.name = f"Frame_{label.replace(' ', '_')}"
    frame.location = location
    if color:
        frame.use_custom_color = True
        frame.color = color
    for n in nodes_list:
        n.parent = frame
    return frame
