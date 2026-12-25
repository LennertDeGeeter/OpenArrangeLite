![Open Arrange Lite — Turn 3D components into 2D sheet layouts](docs/banner.png)

# Open Arrange Lite

Open Arrange Lite is a lightweight add-in compatible with Autodesk Fusion 360, developed to make sheet layout and basic nesting more accessible to users of Fusion for personal use.

The main purpose is to create cut plans and arrange components for manual cutting, CNC routing, laser and plasma cutting, without having to modify your original 3D assembly.

Depending on your workflow, you can:

- Draw your available offcuts and arrange components on the material you already have.
- Draw a single sheet with standard dimensions and let the tool estimate how many sheets you need for your project.
- Select multiple sheets with different dimensions and manually redistribute components between them.

The add-in supports both compact layouts for better material usage and straight-strip layouts for easier manual cutting.

https://github.com/user-attachments/assets/bc11f6df-b3fd-466d-b5da-fcc8f43f0755

## Installation

### 1. Download Open Arrange Lite

1. Scroll to the top of this GitHub page.
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Extract the downloaded ZIP file.
5. Open the extracted folder and locate the **OpenArrangeLite** subfolder.
6. Copy this subfolder to a permanent location on your computer, for example your Documents folder.

Your downloaded folder should look like this:

    Open-Arrange-Lite-main/
    ├── .github/
    ├── docs/
    ├── OpenArrangeLite/       ← This is the folder you need
    ├── .gitignore
    ├── check_layout.py
    └── README.md

### 2. Add Open Arrange Lite to Fusion

1. Open Autodesk Fusion.
2. Go to the **Design** workspace.
3. Open the **Utilities** tab in the top toolbar.
4. Click **Add-Ins → Scripts and Add-Ins** or press **Shift + S**.
5. Open the **Add-Ins** tab.
6. Click the **+** button to add an existing add-in.
7. Navigate to the **OpenArrangeLite** folder you saved earlier.
8. Select the folder and confirm.

### 3. Start the add-in

1. Select **OpenArrangeLite** from the list of add-ins.
2. Enable **Run on Startup** to automatically load the add-in whenever you start Fusion.
3. Click **Run** and close the window.

You can now find Open Arrange Lite under **Design → Solid → Modify → Open Arrange Lite**.

## Make your first layout

Depending on your project, you can start with two different workflows:

- **Using available material** — Draw your leftover sheets and offcuts as separate rectangles in a sketch. Disable **Automatically add sheets** to see if all your components fit on the material you already have.
- **Estimating material requirements** — Draw a single sheet with standard dimensions and enable **Automatically add sheets**. Open Arrange Lite will estimate how many sheets you need for your project.

### Create your layout

1. Draw your sheet material as rectangular sketch profiles on the **root XY plane**.
2. Open **Open Arrange Lite**.
3. Select the **Components** you want to arrange and your **Target sheets**.
4. Adjust the settings and move components between sheets if needed.
5. Check the preview and click **OK**.

Your sheet layout is ready!

## Features and settings

| Feature | Description |
| --- | --- |
| **Automatically add sheets** | Automatically adds extra sheets when your components don't fit. The last selected sheet size is used. Turn this off if you only have a limited number of sheets available. |
| **Create copies** | Keeps your original assembly intact by creating copies of your components in a separate group for each sheet. Turn this off to move the original components instead. |
| **Components** | Select the components or solid bodies you want to arrange. We recommend selecting parts of the same material and thickness. |
| **Target sheets** | Select one or more rectangular sketch profiles representing your available sheet material. Different sheet sizes are supported. |
| **Edge margin** | Set the minimum distance between your components and the edge of the sheet. Useful for trimming damaged edges or leaving room for clamps. |
| **Panel spacing** | Set the minimum distance between components. Take your saw blade thickness, cutting tool diameter or laser kerf into account. |
| **Allow 90° rotation** | Allows components to rotate by 90° for a better fit. Turn this off when working with directional materials such as wood grain. |
| **Live preview** | Shows the layout while you change your settings. Hover over a component in the sheet baskets to highlight it in the preview. <br> **Tip:** On less powerful computers, turn off Live preview to improve performance. Press and hold the **Preview** button to check your layout. Release it to continue changing your settings. |
| **Optimise for manual cutting** | This option is disabled by default to prioritise nesting efficiency and reduce material waste. For example, if your components require one and a half sheets, the tool aims to fill the first sheet as efficiently as possible, leaving more usable material on the second sheet. <br> Enabling this option groups components with matching widths into straight strips. This may slightly reduce material efficiency but can reduce the number of cuts and saw adjustments needed. <br> For example, five drawer fronts with the same width can be cut from a single strip, instead of cutting each front individually. This makes the layout more practical for manual cutting with a table saw or track saw. |
| **Sheet layout** | Gives you more control over the suggested layout using individual sheet baskets. <br> **Drag and drop** — Move components between sheets. <br> **Flip** — Turn a component over to expose the opposite face for machining. <br> **Material usage** — Check the estimated percentage of material used on each sheet. <br> **Reset** — Restore the automatically generated layout. |

> [!WARNING]
>
> Disabling **Create copies** moves your original components and automatically releases Pin and Ground to Parent when you click OK. These will remain released.

## Troubleshooting and common errors

Having trouble with Open Arrange Lite? Find your error message below and follow the suggested steps to solve it.

Click on a category to expand it. Component names and sheet numbers may vary depending on your design.

<details>
<summary><strong>1. Component selection</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Activate the root component first. | In the Fusion Browser, activate the top-level component of your design before opening Open Arrange Lite. |
| Select at least one solid component or body. | Select at least one component containing a solid body. Surface bodies are not supported. |
| Select individual components instead of the entire assembly. | Expand your assembly in the Browser and select the individual components you want to arrange. |
| Select components and one or more rectangular XY profiles. | Make sure both Components and Target sheets contain a valid selection. |
| Empty panel projection. | Check that your component contains valid solid geometry that can be projected onto a flat surface. |

</details>

<details>
<summary><strong>2. Target sheets and sketch geometry</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Use rectangular profiles on the root XY plane. | Activate the root component, expand its Origin folder and create a sketch directly on the XY plane. Sketches inside components, on offset planes or on other construction planes are not supported. |
| Select a rectangular profile without holes. | Draw a simple, closed rectangle without holes or additional geometry inside it. |
| A sheet must have four straight edges. | Remove rounded corners, curves or additional edges from your sheet profile. |
| Invalid rectangle. | Check for overlapping points, disconnected lines or incorrect sketch geometry. Redrawing the rectangle is often the easiest solution. |
| Use a rectangle with right angles. | Make sure all four corners are 90°. Use the Two-Point Rectangle tool in Fusion. |
| Selected sheets overlap. | Move your sheet profiles apart so they don't overlap. |

> [!TIP]
> Your furniture or assembly can be positioned anywhere in your design. Only the target sheet sketches need to be created on the root XY plane.

</details>

<details>
<summary><strong>3. Sheet capacity, spacing and layout</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Check both spacing values. | Enter valid dimensions for Edge margin and Panel spacing. |
| Check spacing and sheet dimensions. | Use positive or zero spacing values. Make sure your edge margin is less than half the smallest sheet dimension. |
| Panel 1 exceeds the usable sheet area. | Check the component dimensions, reduce the edge margin if possible or select a larger sheet. |
| Panel 1 does not fit on the selected sheets. | Enable 90° rotation if possible or select a larger sheet. |
| Too many components for the selected sheets, or a component is too large. Remove components, select more sheets or enable Automatically add sheets. Nothing placed. | Check whether your largest component fits on a sheet. If it does, reduce the number of components, select additional sheets or enable Automatically add sheets. |
| Too many components for straight strips on the selected sheets. Check sheet size, spacing and rotation. | Disable Optimise for manual cutting to try a more compact layout, allow rotation or add more sheets. |
| Sheet 1 is too full. Move a panel to another sheet or adjust spacing. | Move a component to another sheet or adjust your spacing settings. |
| Sheet 1 is too full. Move a component or adjust spacing. | Use the sheet baskets to redistribute your components or click Reset to restore the suggested layout. |
| Selection changed. Reset the layout and check the sheets. | Click Reset and verify your component and target sheet selections. |
| Layout failed. Check the profiles and panel selection. | Clear both selections and try again. Start with a single component and a simple rectangular sheet to identify the problem. |

> [!TIP]
> Adding more sheets will not solve the problem if a single component is larger than the usable area of a sheet. Remember to include the edge margin in your calculations.

</details>

<details>
<summary><strong>4. Grounding, joints and moving original components</strong></summary>

These messages can appear when **Create copies** is disabled. Moving original components is subject to existing assembly constraints in Fusion.

| Error message | How to solve it |
| --- | --- |
| Moving originals requires individual components. Enable Create copies for root bodies. | Enable Create copies or convert your solid bodies into individual components. |
| Enable Create copies for nested components. | Enable Create copies to arrange components inside a subassembly. |
| Component must contain one body and no child components. | Enable Create copies or select a component containing a single solid body without child components. |
| Component is linked. Enable Create copies. | Enable Create copies to arrange externally linked components. |
| Component has joints or belongs to a rigid group. Enable Create copies. | Enable Create copies to preserve your existing assembly relationships. |
| Cannot verify constraints on Component. Enable Create copies. | Fusion could not verify the assembly constraints. Enable Create copies and try again. |
| Component: Fusion could not release grounding. | Enable Create copies or manually disable Pin and Ground to Parent in the Browser. |
| Component: Fusion still reports Pin or Ground to Parent after release. | Right-click the component in the Browser and manually disable the reported setting, or enable Create copies. |
| Component: Fusion did not keep the requested position. | Check for active joints, grounding, pins or other assembly constraints preventing movement. |
| Component: Fusion could not move the original. | Enable Create copies or check whether the component is free to move in your assembly. |

> [!WARNING]
> When Create copies is disabled, Open Arrange Lite automatically releases Pin and Ground to Parent where required. These settings remain disabled after clicking OK. We recommend keeping Create copies enabled when working with an existing assembly.

</details>

<details>
<summary><strong>5. Live preview and sheet baskets</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Live preview failed. Disable Live preview to continue. | Disable Live preview and use the Preview button instead. |
| Preview failed. Check the Fusion log. | Close the tool and try again with fewer components. Check the Fusion log if the problem continues. |
| Preview unavailable. | Check your selections and reopen the tool. Additional information may appear after the message. |
| Preview transform failed. | Try selecting individual components to identify which geometry is causing the problem. |
| Highlight unavailable. | Check that Live preview is enabled. Reopen the tool if highlighting remains unavailable. |
| Connection failed. Reopen Open Arrange Lite. | Close and reopen Open Arrange Lite to restore communication with the sheet baskets. |
| Preview connection failed. Reopen Open Arrange Lite. | Close and reopen the tool. Restart Fusion if the problem continues. |

</details>

<details>
<summary><strong>6. Component placement and appearance</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Cannot start editing the panel copy. | Finish any active sketch or feature editing session and try again. |
| Cannot create the panel copy. | Check the original solid body for geometry issues. Try arranging the component separately. |
| Could not copy appearance for Component. | The geometry may still be copied successfully. Check the appearance of the original component and reapply it manually if needed. This message is recorded in the Fusion log. |
| Panel transform failed. | Check the component geometry and try arranging it separately on a new rectangular sheet. |
| Placement failed. | Reopen the tool and try again with Create copies enabled. If the problem continues, check the Fusion log. |

</details>

<details>
<summary><strong>7. Installation and startup</strong></summary>

| Error message | How to solve it |
| --- | --- |
| Solid > Modify is unavailable. | Switch to the Design workspace and open the Solid tab. Restart the add-in. |
| Could not attach the Fusion event handler. | Stop the add-in, restart Fusion and run the add-in again. |
| Python traceback or unexpected startup error. | Check that all add-in files are present in the correct folder. Stop older versions and reinstall the latest release if needed. |

</details>

<br>Some errors may come directly from the Fusion API and contain additional information that is not listed above.


## About this project

Open Arrange Lite is an independent project developed out of a passion for Autodesk Fusion, woodworking and digital manufacturing. It started with a practical need to simplify the process of arranging components from existing 3D assemblies onto sheet material.

The goal is to complement the existing Fusion workflow by providing a lightweight and accessible tool focused on material optimisation, cut planning, manual cutting, CNC routing, laser and plasma cutting.

Open Arrange Lite is developed using the Fusion API and its own layout algorithms, with respect for Autodesk’s intellectual property and licensing model. It is not intended to reproduce proprietary software, bypass licensing restrictions or unlock features outside the user's existing subscription.

This project is not affiliated with, sponsored by or endorsed by Autodesk.

Autodesk, Autodesk Fusion and Fusion 360 are trademarks or registered trademarks of Autodesk, Inc., and/or its subsidiaries and affiliates.

Developed by **Lennert DG**.
