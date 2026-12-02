# Universal Material Instancer for Blender

[![Blender Version](https://img.shields.io/badge/Blender-3.6%20LTS%20%E2%80%93%205.x-orange.svg)](https://www.blender.org/)
[![Render Engines](https://img.shields.io/badge/Engines-EEVEE%20%7C%20EEVEE%20Next%20%7C%20Cycles-blue.svg)](https://www.blender.org/)
[![Performance](https://img.shields.io/badge/Shader%20Recompilation-0ms%20Instant-brightgreen.svg)](#key-features)
[![Release](https://img.shields.io/badge/Release-v1.0.0-blue.svg)](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/releases/latest)
[![License](https://img.shields.io/badge/License-GPLv3-green.svg)](LICENSE)

Bring **Unreal Engine's Master Material & Material Instancing** workflow straight into Blender!

Stop duplicating materials (`Material.001`, `Material.002`, `Material.003`) just to change a color, roughness, or shader slider on another object. **Universal Material Instancer** lets you share **one Master Material** across any number of objects while driving per-object variations through Object Custom Properties with **0ms shader recompilation**.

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
| Editing the base shader means updating every copy by hand | Edit the Master Material once; every instance updates instantly |
| Viewport freezes while Blender recompiles each duplicated shader | **0ms Recompilation** via GPU-read object attributes |

---

## Key Features

- **Right-Click "Convert to Parameter (Expose)"**: Right-click any shader node in the **Shader Editor**, pick an input socket from the dropdown, give it a **Param Name** (with live empty and duplicate validation), and use the auto-generated `mi_*` **Property Key** or customize it.
- **Smart Defaults & Native UI Controls**: Automatically captures the socket's current value and configures Blender's property metadata — color pickers for `RGBA` / `Vector`, `0.0–1.0` sliders for `Roughness`, `Metallic`, `Alpha`, and `Factor` sockets, and soft ranges for general floats.
- **0ms Viewport Recompilation**: Powered by Blender's native `ShaderNodeAttribute` (`OBJECT` domain), so parameter edits update instantaneously in **EEVEE**, **EEVEE Next**, and **Cycles** without shader recompilation stutters.
- **Shader Editor N-Panel Inspector**: Tweak all exposed parameters for the selected object directly inside `Shader Editor > Sidebar (N) > Material Instancer`.
- **1-Click Jump to Object Custom Properties**: Click **Open Object > Custom Properties** to switch the Properties Editor straight to `Object > Custom Properties` for keyframing, drivers, or advanced editing.
- **Automatic Cleanup & Unused Property Purge**:
  - Clicking `[X]` to unexpose a parameter removes the `ShaderNodeAttribute` node and automatically deletes that custom property from **all objects** using the material.
  - Any leftover `mi_*` properties not tied to an active shader node are flagged under **Unused Properties** with per-item `[X]` removal and a **Clean All** button.
- **Universal Shader Support**: Works with any shader node graph — Principled BSDF, NPR / Cel-Shading, Glass, Emission, or Procedural node setups.

---

## Installation

1. Download **`universal_material_instancer_v1.0.0.zip`** from the [Latest Release](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/releases/latest) page.
   > **Important:** Do **not** unzip the downloaded `.zip` file.
2. Open Blender and go to:
   - **Blender 4.2+ (4.2 LTS, 4.5 LTS, 5.x):**
     `Edit > Preferences > Add-ons` → click the top-right dropdown arrow (`⌄`) → **Install from Disk...** → select `universal_material_instancer_v1.0.0.zip`.
   - **Blender 3.6 – 4.1:**
     `Edit > Preferences > Add-ons` → **Install...** → select `universal_material_instancer_v1.0.0.zip`.
3. Enable the **Universal Material Instancer** checkbox.

---

## Quick Start Guide

1. **Assign one Master Material** to two or more mesh objects.
2. Open the **Shader Editor**, select and right-click any shader node (for example, `Principled BSDF`) → choose **Convert to Parameter (Expose)**.
3. In the popup dialog:
   - Choose the **Socket** you want to expose (e.g., `Base Color`, `Roughness`).
   - Enter a **Param Name** (e.g., `Base Color` — **Property Key** auto-fills as `mi_base_color`).
   - Click **OK**.
4. Press `N` in the **Shader Editor** to open the sidebar and switch to the **Material Instancer** tab.
5. Tweak the parameter for the active object, then select another object using the same material — each object keeps its own independent values in **Material Preview** or **Rendered** shading!
6. Click **Open Object > Custom Properties** anytime to insert animation keyframes or set up drivers in the Properties Editor.
7. Click `[X]` next to any parameter in the sidebar to unexpose it and clean up the custom property across all objects automatically.

---

## Tips & Notes

- **Use Material Preview or Rendered mode**: Solid viewport shading does not evaluate shader node trees, so per-object `ShaderNodeAttribute` overrides are visible in **Material Preview** and **Rendered** modes.
- **Duplicate objects freely (`Shift+D`)**: Duplicated objects carry over their `mi_*` custom properties automatically, ready to be tweaked independently right away.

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
python -c "import os, zipfile; zf = zipfile.ZipFile('universal_material_instancer_v1.0.0.zip', 'w', zipfile.ZIP_DEFLATED); [zf.write(p, f'universal_material_instancer/{p}') for p in ['__init__.py', 'LICENSE']]; [zf.write(os.path.join(r, f), ('universal_material_instancer/' + os.path.join(r, f)).replace(os.sep, '/')) for d in ['core','operators','properties','ui','utils'] for r, _, fs in os.walk(d) if '__pycache__' not in r for f in fs if not f.endswith('.pyc')]; zf.close()"
```

Then install the generated `universal_material_instancer_v1.0.0.zip` in Blender.

---

## Contributing & Feedback

Bug reports, feature ideas, and pull requests are always welcome!
Please open an issue on [GitHub Issues](https://github.com/armanyrs/NPR-Material-Instancer-Add-on/issues).

---

## License & Credits

- **Author**: Armany Saputra ([@armanyrs](https://github.com/armanyrs))
- **License**: [GNU General Public License v3.0 (GPLv3)](LICENSE)
