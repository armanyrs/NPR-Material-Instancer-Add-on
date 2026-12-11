"""Core parameter management logic for Universal Material Instancer."""
from .parameter_manager import (
    get_exposed_parameters_from_tree,
    register_parameter_on_materials_and_objects,
    rename_parameter_in_tree_and_objects,
    sync_missing_parameters_on_object,
    unexpose_parameter,
    get_socket_default_value,
    cleanup_custom_property_from_objects,
    purge_all_unused_properties,
)

__all__ = [
    "get_exposed_parameters_from_tree",
    "register_parameter_on_materials_and_objects",
    "rename_parameter_in_tree_and_objects",
    "sync_missing_parameters_on_object",
    "unexpose_parameter",
    "get_socket_default_value",
    "cleanup_custom_property_from_objects",
    "purge_all_unused_properties",
]
