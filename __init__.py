"""
Parameter Exposer Add-on for Blender.
Simple tool to expose shader node inputs as per-object custom properties
using native ShaderNodeGroups + Attribute nodes (useful for material instancing
with 0ms shader recompilation).
"""

bl_info = {
    "name": "Parameter Exposer",
    "author": "Armany Saputra",
    "version": (2, 1, 0),
    "blender": (3, 6, 0),
    "location": "Shader Editor > Shift+A > Expose Parameter / Sidebar (N) > Parameter Exposer",
    "description": "Expose shader node inputs as per-object custom properties for material instancing with 0ms recompilation",
    "category": "Material",
    "doc_url": "https://github.com/armanyrs/Parameter-Exposer",
    "tracker_url": "https://github.com/armanyrs/Parameter-Exposer/issues",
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
