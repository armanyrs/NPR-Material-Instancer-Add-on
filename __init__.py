"""
Universal Material Instancer Add-on for Blender.
100% Native ShaderNodeGroup Material Parameters with 0ms shader recompilation:
1. Drag a wire from ANY shader socket -> search 'Expose Parameter' (or Shift+A -> 'Expose Parameter')
2. Automatically creates a Tab-openable native Node Group matching the socket type (Color / Factor 0-1 / Float / Vector XYZ)
3. Press F2 on the node (or click Rename in Sidebar) to rename everywhere; press Tab to inspect/customize inside!
"""

bl_info = {
    "name": "Universal Material Instancer",
    "author": "Armany Saputra",
    "version": (2, 0, 0),
    "blender": (3, 6, 0),
    "location": "Shader Editor > Drag Socket / Shift+A > Expose Parameter / Sidebar (N)",
    "description": "Drag from any shader socket and search 'Expose Parameter' for native Tab-openable Material Parameters with 0ms compilation",
    "category": "Material",
    "doc_url": "https://github.com/armanyrs/NPR-Material-Instancer-Add-on",
    "tracker_url": "https://github.com/armanyrs/NPR-Material-Instancer-Add-on/issues",
}

import bpy

if "properties" in locals():
    import importlib
    importlib.reload(utils)
    importlib.reload(properties)
    importlib.reload(core)
    importlib.reload(nodes)
    importlib.reload(operators)
    importlib.reload(ui)
else:
    from . import utils
    from . import properties
    from . import core
    from . import nodes
    from . import operators
    from . import ui


def register():
    properties.register()
    nodes.register()
    operators.register()
    ui.register()


def unregister():
    ui.unregister()
    operators.unregister()
    nodes.unregister()
    properties.unregister()


if __name__ == "__main__":
    register()
