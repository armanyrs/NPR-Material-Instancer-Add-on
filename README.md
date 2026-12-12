# Universal Material Instancer for Blender

[![Blender Version](https://img.shields.io/badge/Blender-3.6%20LTS%20%E2%80%93%205.x-orange.svg)](https://www.blender.org/)
[![Render Engines](https://img.shields.io/badge/Engines-EEVEE%20%7C%20EEVEE%20Next%20%7C%20Cycles-blue.svg)](https://www.blender.org/)
[![Performance](https://img.shields.io/badge/Shader%20Recompilation-0ms%20Instant-brightgreen.svg)](#key-features)
[![Release](https://img.shields.io/badge/Release-v2.0.1-blue.svg)](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/releases/latest)
[![License](https://img.shields.io/badge/License-GPLv3-green.svg)](LICENSE)

Bring **Unreal Engine's Master Material & Material Instancing** workflow natively into Blender!

Stop duplicating materials (`Material.001`, `Material.002`, `Material.003`) just to tweak a color, roughness, metallic slider, or texture scale on another object. **Universal Material Instancer** lets you share **one Master Material** across any number of objects while driving per-object variations through clean Object Custom Properties with **0ms shader recompilation** — using **100% native Blender Node Groups** that feel completely built-in.

---

## Demo Video

[![Watch the Demo Video](https://i.ytimg.com/vi/-YNug_fiRdg/maxresdefault.jpg)](https://www.youtube.com/watch?v=-YNug_fiRdg)

> **Watch on YouTube:** [(Demo) Material instancing system on Blender3D](https://www.youtube.com/watch?v=-YNug_fiRdg)

---

## Why Use It?

| Traditional Blender Workflow | Universal Material Instancer Workflow |
| :--- | :--- |
| Duplicate materials for every color or roughness variation | **1 Master Material** shared across all mesh objects |
| Cluttered `.blend` files filled with `Material.001`, `.002`, ... | Clean material library with zero duplicate bloat |
| Manually wiring `Attribute` nodes + matching Custom Properties per object | **Drag wire from any socket → type `expo` → done!** |
| Viewport freezes while Blender recompiles each duplicated shader | **0ms Recompilation** via GPU-read object attributes |
| Custom Python shader nodes break when sharing `.blend` files | **100% Native Node Groups** — works even without the add-on installed |

---

## Key Features

- **Native Link-Drag Search (`Drag → type "expo"`)**: Drag a wire out of **any** shader input socket (`Base Color`, `Metallic`, `Roughness`, `IOR`, `Scale`, etc.), type `expo`, and drop **Expose Parameter** right into your graph (or spawn via `Shift+A > Material Instancer > Expose Parameter`).
- **Automatic Socket Type Detection**: Automatically inspects the connected socket and sets up the exact matching output and Blender UI control:
  - **Color (`RGBA`)** → Color Picker (`0.0–1.0`)
  - **Factor (`Metallic`, `Roughness`, `Alpha`, `Fac`, etc.)** → Clamped `0.0–1.0` slider
  - **Float (`IOR`, `Scale`, `Emission Strength`, etc.)** → Unclamped float slider
  - **Vector (`Scale`, `Location`, `Normal`, etc.)** → Unclamped `X / Y / Z` vector inputs
- **100% Native, `Tab`-Openable Node Groups**: Every exposed parameter is a real Blender `ShaderNodeGroup` wrapping a native `ShaderNodeAttribute` (`OBJECT` domain). Press **`Tab`** anytime to inspect or customize what's inside (add `Invert Color`, `Map Range`, `ColorRamp`, `Hue/Saturation`, `Math`, etc.). Your `.blend` files stay 100% portable and render identically even on machines without this add-on.
- **Clean Names & Live `F2` Rename**: No technical prefixes — properties use clean, readable names (`Base Color`, `Metallic`, `Texture Scale`). Select any parameter node and press **`F2`** (or click the pencil icon in the N-Panel) to rename it everywhere while **preserving all existing per-object values**.
- **0ms Viewport Recompilation**: Updates happen instantaneously on the GPU in **EEVEE**, **EEVEE Next**, and **Cycles** without shader recompilation stutters.
- **Shader Editor N-Panel Inspector**: Edit all active per-object parameters directly in `Shader Editor > Sidebar (N) > Material Instancer`, with a **1-click jump** to `Object > Custom Properties` for keyframing and drivers.
- **1-Click Sync & Safe Cleanup**:
  - Assigned your Master Material to a brand-new object? Click **Sync Missing Parameters** in the N-Panel to initialize all parameters with their saved default values.
  - Clicking `[X]` unexposes the parameter and cleans it from **all objects** using that material; **Clean All** removes only unused properties created by this add-on (tracked via hidden RNA metadata) without ever touching unrelated rig or add-on custom properties.
- **Universal Shader Support**: Works with Principled BSDF, NPR / Cel-Shading, Glass, Emission, Procedural setups, and nested Node Groups.

---

## Installation

1. Download **`universal_material_instancer_v2.0.1.zip`** from the [Latest Release](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/releases/latest) page.
   > **Important:** Do **not** unzip the downloaded `.zip` file.
2. Open Blender and go to:
   - **Blender 4.2+ (4.2 LTS, 4.5 LTS, 5.x):**
     `Edit > Preferences > Add-ons` → click the top-right dropdown arrow (`⌄`) → **Install from Disk...** → select `universal_material_instancer_v2.0.1.zip`.
   - **Blender 3.6 – 4.1:**
     `Edit > Preferences > Add-ons` → **Install...** → select `universal_material_instancer_v2.0.1.zip`.
3. Enable the **Universal Material Instancer** checkbox.

---

## Quick Start Guide

1. **Assign one Master Material** to two or more mesh objects, and switch the 3D Viewport to **Material Preview** or **Rendered** shading.
2. In the **Shader Editor**, **drag a wire out** of any input socket (for example, `Base Color`, `Metallic`, `Roughness`, or `Mapping > Scale`).
3. Type **`expo`**, select **`Expose Parameter ▸ Param`**, glide the node where you want it, and left-click to place.
   - *(Alternatively, press `Shift+A` → **Material Instancer > Expose Parameter**, place it, and wire its output to any socket.)*
4. The node automatically detects the socket type, names itself cleanly (e.g., `Base Color`, `Metallic`), and creates the Custom Property on every object sharing that material.
5. Press `N` in the **Shader Editor** → open the **Material Instancer** tab:
   - Tweak colors, sliders, or XYZ vectors for the selected object.
   - Select another object sharing the same Master Material — each object now has its own independent look with **0ms shader recompilation**!
6. **Optional extras**:
   - **Rename**: Select the parameter node and press **`F2`** (or click the pencil icon in the sidebar). All objects keep their values under the new name.
   - **Customize inside**: Select the parameter node and press **`Tab`** to open the Node Group and add nodes like `Invert Color`, `Map Range`, or `ColorRamp` between `Attribute` and `Group Output`.
   - **Add to a new object later**: Assign the Master Material to any new object, then click **Sync Missing Parameters** in the sidebar.
   - **Keyframe / Drivers**: Click **Open Object > Custom Properties** to jump straight to `Object > Custom Properties`.
   - **Remove**: Click `[X]` next to a parameter in the sidebar to remove the node and clean up the custom property across all objects.

---

## Tips & Notes

- **Use Material Preview or Rendered mode**: Solid viewport shading does not evaluate shader graphs, so per-object `ShaderNodeAttribute` overrides appear in **Material Preview** and **Rendered** modes.
- **Duplicate objects freely (`Shift+D`)**: Duplicated objects carry over their custom properties automatically, ready to be tweaked independently right away.
- **Clean `Material Instancer` Category**: On Blender 4.0+/5.x, the add-on registers a lightweight bundled Asset Library (`assets/`) so `Expose Parameter` appears cleanly under `Shift+A > Material Instancer` and in Link-Drag Search without cluttering your `.blend` file with unused template groups.

---

## Compatibility

- **Blender Versions**: `3.6 LTS`, `4.0`, `4.1`, `4.2 LTS`, `4.5 LTS`, `5.0`, `5.2+`
- **Render Engines**: EEVEE, EEVEE Next, Cycles
- **Operating Systems**: Windows, macOS, Linux

---

## Building the `.zip` from Source

If you clone the repository and want to package an installable Blender add-on `.zip` yourself (Blender requires a single top-level folder containing `__init__.py`):

```powershell
# From the repository root (PowerShell)
python -c "import os, zipfile; zf = zipfile.ZipFile('universal_material_instancer_v2.0.1.zip', 'w', zipfile.ZIP_DEFLATED); [zf.write(p, f'universal_material_instancer/{p}') for p in ['__init__.py', 'LICENSE']]; [zf.write(os.path.join(r, f), ('universal_material_instancer/' + os.path.join(r, f)).replace(os.sep, '/')) for d in ['assets','core','nodes','operators','properties','ui','utils'] for r, _, fs in os.walk(d) if '__pycache__' not in r for f in fs if not f.endswith('.pyc')]; zf.close()"
```

Then install the generated `universal_material_instancer_v2.0.1.zip` in Blender.

---

## Contributing & Feedback

Bug reports, feature ideas, and pull requests are always welcome!
Please open an issue on [GitHub Issues](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/issues).

---

## License & Credits

- **Author**: Armany Saputra ([@armanyrs](https://github.com/armanyrs))
- **License**: [GNU General Public License v3.0 (GPLv3)](LICENSE)
