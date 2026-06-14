# ChipView – A GUI Tool for Verilog Netlist Visualization and Hierarchy Exploration


ChipView is a GUI-based VLSI floorplanning and netlist visualization tool developed during an internship at IIT Madras RISE Lab. The tool parses Verilog netlists and provides an interactive visual representation of module hierarchy, connectivity, cell types, and hard macros to improve understanding of chip structure in Physical Design workflows.

## Features

* Verilog netlist parsing
* Hierarchical module visualization
* Interactive floorplanning canvas
* Module connectivity visualization
* Hard macro (e.g., SPRAM) detection
* Zoom and pan functionality
* Clickable module and pin popups
* Search functionality for modules/signals
* Export canvas as PNG
* Status bar with live project details

## Tech Stack

### Languages

* Python

### Frameworks & Libraries

* PySide6
* NumPy
* Pandas

### Tools & Platforms

* Git
* GitHub
* VS Code
* Linux

## Project Structure

```bash
ChipView/
│── main.py          # GUI and visualization logic
│── parser.py        # Verilog netlist parser
│── sample.v         # Sample Verilog netlist
│── README.md
```

## How It Works

ChipView parses Verilog netlists and extracts:

* Module hierarchy
* Inputs and outputs
* Wires and connectivity
* Cell types and counts
* Hard macros

The extracted data is visualized in an interactive GUI, allowing users to explore chip modules, connectivity, and structural relationships.

## Screenshots

Add screenshots of:

* Main GUI
* Module hierarchy view
* Interactive canvas
* Hard macro visualization
* Connectivity view

## How to Run

1. Clone the repository:

```bash
git clone https://github.com/yourusername/ChipView.git
cd ChipView
```

2. Install dependencies:

```bash
pip install PySide6 numpy pandas
```

3. Run the application:

```bash
python main.py
```

4. Load a Verilog netlist file through:

**File → Open Netlist**

## Sample Use Case

ChipView can be used to:

* Understand module hierarchy in VLSI designs
* Explore chip connectivity visually
* Identify hard macros and standard cells
* Improve readability of large netlists
* Support Physical Design learning and visualization

## Future Improvements

* Placement algorithms for hard macros
* Enhanced connectivity visualization
* LEF/DEF support
* Improved floorplanning automation
* Advanced EDA-style visualization features

## Acknowledgement

This project was developed as part of an internship project under the guidance of **Prof. Purushothaman**, IIT Madras RISE Lab.

## License

This project is intended for educational and research purposes.
