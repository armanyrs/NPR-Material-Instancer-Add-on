# Universal Material Instancer v2.0 — Unreal-Style Parameter UX Design

## Goal
Replace the cumbersome node-dropdown workflow and technical `mi_` prefix with a fast, intuitive Unreal Engine-inspired workflow in Blender's Shader Editor:
1. **Direct Right-Click on Socket Value** (`Convert to Parameter`) — zero socket dropdowns, single pre-filled name field.
2. **`Shift+A` → Material Parameter** (`Color`, `Float`, `Vector`) — spawn ready-to-wire parameter nodes directly at the cursor.
3. **Clean Property Names (No `mi_` Prefix)** — exact user-chosen parameter names (e.g., `Base Color`, `Roughness`, `Texture Scale`) used directly as both `ShaderNodeAttribute.attribute_name` and Object Custom Property keys.

## Architecture

### 1. Styled Native `ShaderNodeAttribute`
- Uses Blender's native `ShaderNodeAttribute` (`attribute_type = 'OBJECT'`) so `.blend` files remain 100% portable without NodeGroup datablock bloat.
- Visual polish:
  - `attribute_name = param_name`, `label = param_name`.
  - Custom Unreal-inspired parameter header tint (`use_custom_color = True`, `color = (0.14, 0.36, 0.30)`), `width = 180`.
  - Irrelevant output sockets are hidden (`RGBA` shows only `Color`; `VECTOR` shows only `Vector`; `VALUE`/`INT`/`BOOLEAN` shows only `Fac`).

### 2. Hidden RNA Tracker & Material Registry (`properties/tracker_props.py`)
- **`Object.umi_tracker`** (`PointerProperty`): Stores `tracked_keys_json` (JSON list of custom property keys created by this add-on on that object). Invisible in `Object > Custom Properties` because Blender filters RNA-defined properties.
- **`Material.umi_registry`** (`PointerProperty`): Stores `params_json` (JSON dict mapping `param_name -> {"type", "default", "is_factor"}`) so newly assigned objects can sync parameters with exact original defaults and UI subtypes.
- Unexpose (`[X]`) removes the Attribute node, removes the parameter from `Material.umi_registry`, and deletes `obj[param_name]` + untracks it from all objects no longer requiring it.
- Unused Properties / Clean All inspects only `Object.umi_tracker` keys not active on any assigned material, ensuring unrelated user custom properties are never touched.

### 3. Operators (`operators/expose_parameter.py`)
- **`MI_OT_ConvertSocketToParameter` (`mi.convert_socket_to_parameter`)**:
  - Hooked into `bpy.types.UI_MT_button_context_menu` when right-clicking an enabled, unlinked exposable input socket (`RGBA`, `VECTOR`, `VALUE`, `INT`, `BOOLEAN`) inside a `ShaderNodeTree`.
  - Captures `(node.name, socket.identifier)` from `context.button_pointer`.
  - Single-field popup (`Parameter Name`) pre-filled with a clean unique default name (press Enter immediately or customize).
  - Wires styled `ShaderNodeAttribute` into the socket and initializes custom properties on all objects using that material (including via NodeGroups).
- **`MI_OT_AddParameterNode` (`mi.add_parameter_node`) + `MI_MT_AddParameterMenu`**:
  - Hooked into `bpy.types.NODE_MT_add` under `Material Parameter` (`Color Parameter`, `Float Parameter`, `Vector Parameter`).
  - Spawns styled `ShaderNodeAttribute` at `space_data.cursor_location` with chosen name and default value, and initializes custom properties on all objects using the material.
- **`MI_OT_SyncObjectParameters` (`mi.sync_object_parameters`)**:
  - One-click sync for objects assigned a Master Material after parameters were already exposed.
- **`MI_OT_UnexposeParameter` (`mi.unexpose_parameter`)** & **`MI_OT_CleanUnusedProperties` (`mi.clean_unused_properties`)**:
  - Clean unexpose and safe tracker-based cleanup.
- Old `NODE_MT_context_menu` node-body dropdown is completely removed.

### 4. UI (`ui/main_panel.py`)
- Displays active exposed parameters with native Color Picker / Float Slider / unclamped XYZ Vector controls.
- Displays **Sync Missing Parameters** button whenever the active object lacks any exposed parameter from its active material.
- Displays **Unused Properties** + **Clean All** based on `Object.umi_tracker`.
- Retains **Open Object > Custom Properties** shortcut.

### 5. Compatibility & Verification
- Verified across Blender 3.6 LTS, 4.5 LTS, and 5.2 LTS via automated headless tests and isolated `.zip` install tests.
