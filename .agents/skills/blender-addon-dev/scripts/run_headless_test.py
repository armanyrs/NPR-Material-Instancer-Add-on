"""
Headless Blender Test Suite for Universal Material Instancer v2.0.2
(100% Pure-Python Native ShaderNodeGroup — zero .blend files, zero Asset Browser entries).
"""
import sys
import os


def run_tests():
    cwd = os.getcwd()
    if cwd not in sys.path:
        sys.path.insert(0, cwd)

    print("=" * 60)
    print(f"[TEST RUNNER] Python: {sys.version}")

    try:
        import bpy
        print(f"[TEST RUNNER] Blender: {bpy.app.version_string}")
        print("=" * 60)

        # 1. Register Add-on
        print("\n[STEP 1] Testing Pure-Python Add-on Registration...")
        import importlib.util
        init_path = os.path.join(cwd, "__init__.py")
        spec = importlib.util.spec_from_file_location(
            "universal_material_instancer",
            init_path,
            submodule_search_locations=[cwd],
        )
        addon = importlib.util.module_from_spec(spec)
        sys.modules["universal_material_instancer"] = addon
        spec.loader.exec_module(addon)

        addon.register()
        assert bpy.types.Node.bl_rna_get_subclass_py("ShaderNodeExposeParameter") is None
        assert bpy.context.preferences.filepaths.asset_libraries.get("Universal Material Instancer") is None, "Must NOT register any Asset Library"
        assert hasattr(bpy.types.Object, "umi_tracker")
        assert hasattr(bpy.types.Material, "umi_registry")
        assert hasattr(bpy.types.NodeTree, "umi_param_meta")
        print("  ✓ Registered pure-Python v2.0.2 add-on cleanly (zero Asset Library / zero .blend).")

        # 2. Create 3 Cubes Sharing 1 Master Material
        print("\n[STEP 2] Creating 3 Cubes Sharing Master Material...")
        cubes = []
        mat = bpy.data.materials.new(name="M_Master_PBR")
        if hasattr(mat, "use_nodes"):
            mat.use_nodes = True

        for i in range(3):
            bpy.ops.mesh.primitive_cube_add(location=(i * 3, 0, 0))
            c = bpy.context.active_object
            c.name = f"Test_Cube_{i + 1}"
            c.data.materials.append(mat)
            cubes.append(c)

        principled = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        mapping = mat.node_tree.nodes.new('ShaderNodeMapping')

        # 3. Test Shift+A -> Expose Parameter -> Connect to Metallic, Base Color, Scale, Roughness
        print("\n[STEP 3] Testing Shift+A 'Expose Parameter' -> Connect to Metallic, Base Color, Scale, Roughness...")
        from universal_material_instancer.nodes.expose_parameter_node import (
            finalize_connected_pending_groups,
            sync_f2_label_renames,
            _get_group_output_names,
        )

        def spawn_and_connect(target_socket):
            assert bpy.ops.mi.add_expose_parameter(use_transform=False) == {'FINISHED'}
            node = mat.node_tree.nodes.active
            assert node.type == 'GROUP' and node.show_options is False
            assert node.node_tree.umi_param_meta.is_pending_connect is True
            mat.node_tree.links.new(node.outputs['Param'], target_socket)
            finalize_connected_pending_groups()
            return node

        metal_node = spawn_and_connect(principled.inputs['Metallic'])
        color_node = spawn_and_connect(principled.inputs['Base Color'])
        scale_node = spawn_and_connect(mapping.inputs['Scale'])
        rough_node = spawn_and_connect(principled.inputs['Roughness'])

        assert metal_node.label == "Metallic" and metal_node.show_options is False and metal_node.use_custom_color is False
        assert _get_group_output_names(metal_node.node_tree) == ["Value"] and metal_node.outputs['Value'].is_linked
        assert next(n for n in metal_node.node_tree.nodes if n.type == 'ATTRIBUTE').attribute_name == "Metallic"

        assert color_node.label == "Base Color" and _get_group_output_names(color_node.node_tree) == ["Color"]
        assert scale_node.label == "Scale" and _get_group_output_names(scale_node.node_tree) == ["Vector"]
        assert rough_node.label == "Roughness" and _get_group_output_names(rough_node.node_tree) == ["Value"]

        for c in cubes:
            assert isinstance(c["Metallic"], float) and c.id_properties_ui("Metallic").as_dict().get("max") == 1.0
            assert c.id_properties_ui("Base Color").as_dict().get("subtype") == 'COLOR'
            assert c.id_properties_ui("Scale").as_dict().get("subtype") == 'XYZ'
            assert c.id_properties_ui("Roughness").as_dict().get("max") == 1.0

        cubes[0]["Scale"] = [-2.5, 5.0, 10.0]
        assert list(cubes[0]["Scale"]) == [-2.5, 5.0, 10.0]
        print("  ✓ Auto-finalized Metallic (0-1), Base Color (Color), Scale (XYZ unclamped), Roughness (0-1)!")

        # 4. Test Live F2 Rename on NodeGroup (Preserving Per-Object Values!)
        print("\n[STEP 4] Testing Live F2 Rename on NodeGroup (Preserving Per-Object Values)...")
        cubes[0]["Metallic"] = 0.9
        cubes[1]["Metallic"] = 0.2
        cubes[2]["Metallic"] = 0.5

        metal_node.label = "Armor Metal"
        sync_f2_label_renames()
        assert "Metallic" not in cubes[0]
        assert round(cubes[0]["Armor Metal"], 2) == 0.9
        assert round(cubes[1]["Armor Metal"], 2) == 0.2
        assert round(cubes[2]["Armor Metal"], 2) == 0.5
        assert metal_node.node_tree.name == "Armor Metal"
        assert next(n for n in metal_node.node_tree.nodes if n.type == 'ATTRIBUTE').attribute_name == "Armor Metal"
        print("  ✓ F2 rename synced NodeGroup, internal Attribute, and all 3 cubes while preserving values!")

        # 5. Test N-Panel Rename Operator
        print("\n[STEP 5] Testing N-Panel Rename Operator (Base Color -> Primary Albedo)...")
        cubes[0]["Base Color"] = [1.0, 0.25, 0.0, 1.0]
        assert bpy.ops.mi.rename_parameter(old_name="Base Color", new_name="Primary Albedo") == {'FINISHED'}
        assert color_node.label == "Primary Albedo" and color_node.node_tree.name == "Primary Albedo"
        assert "Base Color" not in cubes[0] and [round(v, 2) for v in cubes[0]["Primary Albedo"]] == [1.0, 0.25, 0.0, 1.0]
        print("  ✓ N-Panel Rename migrated 'Base Color' -> 'Primary Albedo' cleanly!")

        # 6. Test Sync Missing Parameters on a Brand-New Object
        print("\n[STEP 6] Testing 'Sync Missing Parameters' on a New Object...")
        bpy.ops.mesh.primitive_cube_add(location=(9, 0, 0))
        cube4 = bpy.context.active_object
        cube4.name = "Test_Cube_4"
        cube4.data.materials.append(mat)
        cubes.append(cube4)

        assert "Primary Albedo" not in cube4 and "Armor Metal" not in cube4
        assert bpy.ops.mi.sync_object_parameters() == {'FINISHED'}
        for key in ("Armor Metal", "Primary Albedo", "Scale", "Roughness"):
            assert key in cube4, f"Synced key '{key}' missing on Test_Cube_4"
        print("  ✓ New object synced all 4 parameters cleanly!")

        # 7. Test Safe Unused Cleanup (Preserving Unrelated User Properties)
        print("\n[STEP 7] Testing Safe Unused Cleanup...")
        cubes[0]["my_unrelated_rig_prop"] = 42
        mat.node_tree.nodes.remove(color_node)

        from universal_material_instancer.core.parameter_manager import get_unused_tracked_keys
        unused = get_unused_tracked_keys(cubes[0])
        assert "Primary Albedo" in unused and "my_unrelated_rig_prop" not in unused
        assert bpy.ops.mi.clean_unused_properties() == {'FINISHED'}
        for c in cubes:
            assert "Primary Albedo" not in c
        assert cubes[0]["my_unrelated_rig_prop"] == 42
        print("  ✓ Cleaned dangling property while keeping unrelated custom properties untouched!")

        # 8. Test Unexpose Parameter ([X]) Removes NodeGroup & Orphan Tree
        print("\n[STEP 8] Testing Unexpose Parameter ([X])...")
        assert bpy.ops.mi.unexpose_parameter(property_key="Armor Metal") == {'FINISHED'}
        assert "Armor Metal" not in bpy.data.node_groups
        for c in cubes:
            assert "Armor Metal" not in c
        print("  ✓ Unexposed 'Armor Metal', removed NodeGroup datablock, and cleaned all 4 cubes!")

        # 9. Clean Unregistration
        print("\n[STEP 9] Testing Clean Unregistration...")
        addon.unregister()
        assert not hasattr(bpy.types.Object, "umi_tracker")
        assert not hasattr(bpy.types.Material, "umi_registry")
        assert not hasattr(bpy.types.NodeTree, "umi_param_meta")
        print("  ✓ Cleanly unregistered.")

        print("\n" + "=" * 60)
        print(">>> ALL PURE-PYTHON v2.0.2 TESTS PASSED! (100% OK) <<<")
        print("=" * 60)

    except Exception:
        import traceback
        print(f"\n[FATAL ERROR] Test suite failed:\n{traceback.format_exc()}")
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
