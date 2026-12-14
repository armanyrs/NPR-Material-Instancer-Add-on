# Parameter Exposer

[![Blender](https://img.shields.io/badge/Blender-3.6%20LTS%20%E2%80%93%205.x-orange.svg)](https://www.blender.org/)
[![Release](https://img.shields.io/badge/Release-v2.1.0-blue.svg)](https://github.com/armanyrs/Parameter-Exposer/releases/latest)
[![License](https://img.shields.io/badge/License-GPLv3-green.svg)](LICENSE)

A simple Blender add-on that exposes shader node inputs as per-object **Custom Properties** using native Node Groups and `ShaderNodeAttribute` (`Object` domain).

Share **one material** across multiple objects and tweak each object's color, roughness, metallic, or vector values independently — great for **material instancing** with **0ms shader recompilation** (EEVEE, EEVEE Next, and Cycles).

---

## Demo

[![Watch Demo on YouTube](https://i.ytimg.com/vi/-YNug_fiRdg/maxresdefault.jpg)](https://www.youtube.com/watch?v=-YNug_fiRdg)

[(Demo) Material instancing system on Blender3D](https://www.youtube.com/watch?v=-YNug_fiRdg)

---

## What It Does

- **`Shift+A` → `Expose Parameter`**: Spawn the node and plug it into any shader input socket (`Base Color`, `Metallic`, `Roughness`, `Scale`, etc.).
- **Auto-Detects Socket Type**: Automatically sets up the matching output and UI control (`Color`, `0–1` Factor slider, Float, or `XYZ` Vector) and creates clean Object Custom Properties on all objects using that material.
- **100% Native Node Groups**: Press **`Tab`** anytime to see or customize what's inside (`Invert Color`, `Map Range`, `ColorRamp`, etc.). Your `.blend` files still work even without this add-on installed.
- **Rename with `F2`**: Select the node and press **`F2`** (or use the pencil icon in the sidebar) to rename the parameter everywhere while keeping existing per-object values.
- **Simple Sidebar (`N` → `Parameter Exposer`)**: Tweak values per object, sync missing parameters onto new objects, clean unused properties safely, or jump to `Object > Custom Properties`.

---

## Installation

1. Download **`parameter_exposer_v2.1.0.zip`** from the [Releases](https://github.com/armanyrs/Parameter-Exposer/releases/latest) page (do not unzip it).
2. In Blender:
   - **Blender 4.2+ / 5.x**: `Edit > Preferences > Add-ons` → top-right dropdown (`⌄`) → **Install from Disk...** → select `parameter_exposer_v2.1.0.zip`.
   - **Blender 3.6 – 4.1**: `Edit > Preferences > Add-ons` → **Install...** → select `parameter_exposer_v2.1.0.zip`.
3. Enable **Parameter Exposer**.

---

## How to Use

1. Assign the same material to two or more objects and switch the viewport to **Material Preview** or **Rendered**.
2. In the **Shader Editor**, press **`Shift+A` → `Expose Parameter`**, place the node, and connect **`Param`** to any input socket (e.g., `Base Color`, `Metallic`, `Roughness`, `Scale`).
3. Open the Shader Editor sidebar (`N`) → **Parameter Exposer** tab to tweak each object's values independently.
4. Optional:
   - Press **`F2`** on the node to rename the parameter.
   - Press **`Tab`** on the node to customize the graph inside.
   - Click **Sync Missing Parameters** if you assign the material to a new object later.
   - Click `[X]` in the sidebar to remove the parameter and clean it up across all objects.

---

## Compatibility & License

- **Blender**: 3.6 LTS, 4.x, 5.x (EEVEE, EEVEE Next, Cycles — Windows, macOS, Linux)
- **Author**: Armany Saputra ([@armanyrs](https://github.com/armanyrs))
- **License**: [GPLv3](LICENSE)
