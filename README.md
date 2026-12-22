# NovaSolver Studio for FreeCAD

Send selected shapes to **NovaSolver Studio** as STEP and bring a Genesis topology optimization result back into a FreeCAD document. The two commands operate on demand. The solver is a separate application.

## Requirements

- FreeCAD 26.3.0 or later. The review build was exercised on Windows with FreeCAD 26.3 and Studio 0.8.0. Other systems and earlier FreeCAD releases still need testing.
- [NovaSolver Studio](https://github.com/novasolver/novasolver-studio/releases) 0.8.0 or later on the same computer. Start the desktop application before sending parts or requesting results.
- No Python packages to install. This workbench uses FreeCAD's Python and Qt bindings.

Local transfers show a modal progress window. FreeCAD can repaint during requests. Wait for completion or timeout before editing the document. A transfer in progress cannot be cancelled. Stale results are never imported.

## Install for review

1. Close FreeCAD. If a copy of the NovaSolver Studio workbench was installed by Studio, move the old workbench folder outside Mod first. Do not load both versions.
2. Download [the main branch archive](https://github.com/novasolver/freecad-novasolver-studio/archive/refs/heads/main.zip) and extract it. Put the folder containing `package.xml` in your user `Mod` directory. FreeCAD's Python console shows the parent directory with `FreeCAD.getUserAppDataDir()`. The expected layout is `Mod/NovaSolverStudio/package.xml` alongside `Mod/NovaSolverStudio/freecad/novasolver/init_gui.py`.
3. Restart FreeCAD and choose **NovaSolver Studio** in the workbench selector. To uninstall, close FreeCAD and remove just this workbench folder.

## Try a part

1. Create a solid box in FreeCAD. Select the solid or activate a Part Design body.
2. Choose **Send to NovaSolver Studio**. A new case is created in the running Studio instance. Open the case in Studio and inspect the units, faces and orientation.
3. Choose supports and loads in Studio. Run Genesis and inspect warnings before importing. The workbench does not set boundary conditions or launch a solve.
4. Choose **Import Genesis result**. Extruded shapes preferentially return as STEP solids. Otherwise a mesh is inserted, with STL coordinates scaled from metres to millimetres. The original part remains in the document. Undo the import with FreeCAD's Undo command.

A document stores its latest case association. If there is no match, a chooser can list recent results. Check the case ID. Editing a part in FreeCAD does not update the Studio case. Send the revised shape again. An imported shape needs a separate analysis before use. No design approval is implied.

## Data and connections

- Only when you invoke a command, the workbench reads Studio's local running-port file and checks the service on IPv4 loopback. It does not start another application, open a website, use proxy settings or follow redirects.
- Send exports a temporary STEP file, including any labels and attributes emitted by FreeCAD, and transfers it to the local Studio API. Studio retains the case and geometry in its own workspace. The case ID and STEP digest are saved in the FreeCAD document metadata.
- Import requests local case and result metadata and downloads the selected geometry into a temporary directory. Temporary files are removed after each operation under normal conditions. Result geometry and labels remain in the document.
- The local API is intended for a trusted machine. The service check does not authenticate another process on your computer. Use only trusted Studio installations. The workbench sends no telemetry. Studio's own settings and optional AI integrations are separate.

## Review and support

This is a candidate for the FreeCAD Addon Index. The main branch is the stable review branch. The workbench is adapted from [the Studio integration](https://github.com/novasolver/novasolver-studio/tree/7661101d450107e4a981cad14fad0d7448fdfcfb/integrations/freecad). It uses a namespaced FreeCAD module and requires Studio to be running.

[Report a problem](https://github.com/novasolver/freecad-novasolver-studio/issues) with versions and a small synthetic example. Keep private CAD files, logs, local paths and personal details out of public issues. For sensitive reports use the maintainer contact in `package.xml`.

Licensed under [GPL-3.0-or-later](LICENSE.txt).
