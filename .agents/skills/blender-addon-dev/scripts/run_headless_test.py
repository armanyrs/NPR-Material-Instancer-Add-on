"""
Headless Blender Test Suite for Universal Material Instancer v2.0
(100% Native ShaderNodeGroup Architecture — Tab-openable, zero ShaderNodeCustomGroup).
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
        print("\n[STEP 1] Testing Add-on Registration...")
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
        assert bpy.types.Node.bl_rna_get_subclass_py("ShaderNodeExposeParameter") is None, "Must NOT register ShaderNodeCustomGroup"
        assert hasattr(bpy.types.Object, "umi_tracker")
        assert hasattr(bpy.types.Material, "umi_registry")
        assert hasattr(bpy.types.NodeTree, "umi_param_meta")
        print("  ✓ Registered 100% native ShaderNodeGroup add-on cleanly.")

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

        # 3. Test Single-Entry Asset Library Link-Drag -> In-Place Native NodeGroup Finalization
        print("\n[STEP 3] Testing Single-Entry Asset Library Link-Drag -> In-Place Native ShaderNodeGroup...")
        from universal_material_instancer.nodes.expose_parameter_node import (
            ensure_link_drag_template_group,
            convert_template_group_nodes,
            sync_f2_label_renames,
            _get_group_output_names,
            _get_bundled_assets_dir,
            TEMPLATE_GROUP_NAME,
            ASSET_LIBRARY_NAME,
            ASSET_CATALOG_UUID,
        )
        if bpy.app.version >= (4, 0, 0):
            ensure_link_drag_template_group()
            lib = bpy.context.preferences.filepaths.asset_libraries.get(ASSET_LIBRARY_NAME)
            assert lib is not None, "Bundled 'Universal Material Instancer' Asset Library must be registered on 4.0+/5.x"
            blend_path = os.path.join(_get_bundled_assets_dir(), "expose_parameter.blend")
            with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
                data_to.node_groups = [TEMPLATE_GROUP_NAME]
            tpl = bpy.data.node_groups.get(TEMPLATE_GROUP_NAME)
            assert tpl is not None and tpl.asset_data is not None
            assert tpl.asset_data.catalog_id == ASSET_CATALOG_UUID, f"Expected catalog UUID {ASSET_CATALOG_UUID}, got {tpl.asset_data.catalog_id}"
        else:
            tpl = ensure_link_drag_template_group()
            assert tpl is not None and tpl.name == TEMPLATE_GROUP_NAME and tpl.use_fake_user is True
        assert _get_group_output_names(tpl) == ["Param"]

        # Simulate Link-Drag drops on Metallic, Base Color, and Mapping Scale
        drag_metal = mat.node_tree.nodes.new('ShaderNodeGroup')
        drag_metal.node_tree = tpl
        drag_metal.location = (-300.0, 0.0)
        mat.node_tree.links.new(drag_metal.outputs['Param'], principled.inputs['Metallic'])

        drag_color = mat.node_tree.nodes.new('ShaderNodeGroup')
        drag_color.node_tree = tpl
        drag_color.location = (-300.0, 160.0)
        mat.node_tree.links.new(drag_color.outputs['Param'], principled.inputs['Base Color'])

        drag_scale = mat.node_tree.nodes.new('ShaderNodeGroup')
        drag_scale.node_tree = tpl
        drag_scale.location = (-500.0, -100.0)
        mat.node_tree.links.new(drag_scale.outputs['Param'], mapping.inputs['Scale'])

        convert_template_group_nodes()

        # Verify ALL 3 remained native ShaderNodeGroup nodes in-place (same node object!)
        assert drag_metal.type == 'GROUP' and drag_metal.label == "Metallic"
        assert drag_metal.use_custom_color is False, "Must keep native green NodeGroup appearance"
        assert drag_metal.show_options is False, "Browse Node Tree / Fake User row must be hidden"
        assert _get_group_output_names(drag_metal.node_tree) == ["Value"]
        assert drag_metal.outputs['Value'].is_linked
        assert drag_metal.node_tree.umi_param_meta.is_param_group is True
        inner_metal_attr = next(n for n in drag_metal.node_tree.nodes if n.type == 'ATTRIBUTE')
        assert inner_metal_attr.attribute_type == 'OBJECT' and inner_metal_attr.attribute_name == "Metallic"

        assert drag_color.type == 'GROUP' and drag_color.label == "Base Color"
        assert _get_group_output_names(drag_color.node_tree) == ["Color"]
        assert drag_color.outputs['Color'].is_linked

        assert drag_scale.type == 'GROUP' and drag_scale.label == "Scale"
        assert _get_group_output_names(drag_scale.node_tree) == ["Vector"]
        assert drag_scale.outputs['Vector'].is_linked

        for c in cubes:
            assert isinstance(c["Metallic"], float) and c.id_properties_ui("Metallic").as_dict().get("max") == 1.0
            assert c.id_properties_ui("Base Color").as_dict().get("subtype") == 'COLOR'
            assert c.id_properties_ui("Scale").as_dict().get("subtype") == 'XYZ'

        cubes[0]["Scale"] = [-2.5, 5.0, 10.0]
        assert list(cubes[0]["Scale"]) == [-2.5, 5.0, 10.0]
        print("  ✓ In-place native ShaderNodeGroup finalization worked for Metallic, Base Color, and Scale!")

        # 4. Test Shift+A Unlinked Operator -> Connect Later -> Auto-Finalize
        print("\n[STEP 4] Testing Shift+A Unlinked Expose Parameter -> Connect to Roughness...")
        assert bpy.ops.mi.add_expose_parameter(use_transform=False) == {'FINISHED'}
        pending_node = mat.node_tree.nodes.active
        assert pending_node.type == 'GROUP' and pending_node.node_tree.umi_param_meta.is_pending_connect is True
        assert pending_node.show_options is False, "Pending Shift+A node must hide Browse/Fake User row"

        mat.node_tree.links.new(pending_node.outputs['Param'], principled.inputs['Roughness'])
        convert_template_group_nodes()
        assert pending_node.label == "Roughness"
        assert pending_node.node_tree.umi_param_meta.is_pending_connect is False
        assert _get_group_output_names(pending_node.node_tree) == ["Value"]
        assert "Roughness" in cubes[0] and cubes[0].id_properties_ui("Roughness").as_dict().get("max") == 1.0
        print("  ✓ Shift+A unlinked NodeGroup auto-finalized cleanly upon connecting to Roughness!")

        # 5. Test Live F2 Rename on Node Group (Preserving Per-Object Values!)
        print("\n[STEP 5] Testing Live F2 Rename on NodeGroup (Preserving Per-Object Values)...")
        cubes[0]["Metallic"] = 0.9
        cubes[1]["Metallic"] = 0.2
        cubes[2]["Metallic"] = 0.5

        drag_metal.label = "Armor Metal"
        sync_f2_label_renames()
        assert "Metallic" not in cubes[0]
        assert round(cubes[0]["Armor Metal"], 2) == 0.9
        assert round(cubes[1]["Armor Metal"], 2) == 0.2
        assert round(cubes[2]["Armor Metal"], 2) == 0.5
        assert drag_metal.node_tree.name == "Armor Metal"
        assert next(n for n in drag_metal.node_tree.nodes if n.type == 'ATTRIBUTE').attribute_name == "Armor Metal"
        print("  ✓ F2 rename synced NodeGroup, internal Attribute, and all 3 cubes while preserving values!")

        # 6. Test N-Panel Rename Operator
        print("\n[STEP 6] Testing N-Panel Rename Operator (Base Color -> Primary Albedo)...")
        cubes[0]["Base Color"] = [1.0, 0.25, 0.0, 1.0]
        assert bpy.ops.mi.rename_parameter(old_name="Base Color", new_name="Primary Albedo") == {'FINISHED'}
        assert drag_color.label == "Primary Albedo"
        assert drag_color.node_tree.name == "Primary Albedo"
        assert "Base Color" not in cubes[0] and [round(v, 2) for v in cubes[0]["Primary Albedo"]] == [1.0, 0.25, 0.0, 1.0]
        print("  ✓ N-Panel Rename migrated 'Base Color' -> 'Primary Albedo' cleanly!")

        # 7. Test Sync Missing Parameters on a Brand-New Object
        print("\n[STEP 7] Testing 'Sync Missing Parameters' on a New Object...")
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

        # 8. Test Safe Unused Cleanup (Preserving Unrelated User Properties)
        print("\n[STEP 8] Testing Safe Unused Cleanup...")
        cubes[0]["my_unrelated_rig_prop"] = 42
        mat.node_tree.nodes.remove(drag_color)

        from universal_material_instancer.core.parameter_manager import get_unused_tracked_keys
        unused = get_unused_tracked_keys(cubes[0])
        assert "Primary Albedo" in unused and "my_unrelated_rig_prop" not in unused
        assert bpy.ops.mi.clean_unused_properties() == {'FINISHED'}
        for c in cubes:
            assert "Primary Albedo" not in c
        assert cubes[0]["my_unrelated_rig_prop"] == 42
        print("  ✓ Cleaned dangling property while keeping unrelated custom properties untouched!")

        # 9. Test Unexpose Parameter ([X]) Removes NodeGroup & Orphan Tree
        print("\n[STEP 9] Testing Unexpose Parameter ([X])...")
        assert bpy.ops.mi.unexpose_parameter(property_key="Armor Metal") == {'FINISHED'}
        assert "Armor Metal" not in bpy.data.node_groups, "Orphan parameter NodeGroup datablock should be cleaned up"
        for c in cubes:
            assert "Armor Metal" not in c
        print("  ✓ Unexposed 'Armor Metal', removed NodeGroup datablock, and cleaned all 4 cubes!")

        # 10. Clean Unregistration
        print("\n[STEP 10] Testing Clean Unregistration...")
        addon.unregister()
        assert not hasattr(bpy.types.Object, "umi_tracker")
        assert not hasattr(bpy.types.Material, "umi_registry")
        assert not hasattr(bpy.types.NodeTree, "umi_param_meta")
        print("  ✓ Cleanly unregistered.")

        print("\n" + "=" * 60)
        print(">>> ALL NATIVE NODEGROUP TESTS PASSED! (100% OK) <<<")
        print("=" * 60)

    except Exception:
        import traceback
        print(f"\n[FATAL ERROR] Test suite failed:\n{traceback.format_exc()}")
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
