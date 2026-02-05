# Copilot Instructions - Espectro NCh2369:25 Generator

## Project Overview
This is a **Tkinter-based GUI application** for generating seismic response spectra according to the Chilean standard NCh2369:2025. The app calculates elastic acceleration spectra for different soil types, occupancy categories, and seismic zones, then visualizes and exports results.

**Key File**: [interfaz.py](interfaz.py) (single monolithic application file)

## Architecture & Data Flow

### Main Components
1. **EspectroApp Class** - Single GUI controller managing all UI and calculations
   - `_setup_ui()` - Builds two-panel layout: input panel (left) + visualization panel (right)
   - `calcular_espectro()` - Core computational logic for spectrum calculation
   - `exportar_datos()` - Excel export with embedded matplotlib figure
   - `copiar_grafico()` - Clipboard integration for Windows

### Data Model
- **Input Parameters**: Category (I-IV), Seismic Zone (1-3), Soil Type (A-F), R-factor, damping ratio (ξ), optional custom period (TH)
- **Calculated Data**: Stores in `self.data_cache` (pandas DataFrame: columns T [s] and Sa [g])
- **Soil Parameters Dictionary**: Hard-coded in `calcular_espectro()` with 6 parameters per soil type (S, r, T0, p, q, T1)

### Visualization Pipeline
- **Matplotlib Figure** created directly (not via pyplot) to avoid threading issues with Tkinter
- Three reference lines: Cmin (red dashed), Cmax (blue dashed), Cv (green dotted)
- Spectrum curve includes fill between Cmin and design spectrum
- Smart annotation positioning for custom period (TH) based on peak location
- Canvas redraw required after each `ax.clear()` call

## Critical Implementation Patterns

### Tkinter + Matplotlib Integration
```python
# Always use figure created at init, clear and redraw on updates
self.ax.clear()
# ... plotting code ...
self.canvas.draw()  # REQUIRED - updates the widget
```

### Spectrum Calculation Logic
The algorithm in `calcular_espectro()` follows this sequence:
1. Reference spectrum: `S_aH_TH = A_r * S * ((1 + r*(T_H/T_0)^p) / (1 + (T_H/T_0)^q))`
2. Design spectrum reduction via `R_star` (depends on T* vs Cr*T1 threshold)
3. Damping adjustment: multiply by `(0.05/ξ)^0.4`
4. Truncate to bounds: `max(Cmin, min(Cmax, Sa_computed))`

**Important**: The `R_star` calculation has three cases based on R value and period ratio.

### Export Pipeline
- Uses `openpyxl` library for multi-sheet Excel export
- Sheet 1 ("Resumen"): parameters table + matplotlib figure as embedded image
- Sheet 2 ("Datos Curva"): complete T/Sa data points
- Image generation: matplotlib → PNG in memory → openpyxl

### Optional Dependencies
- `win32clipboard + PIL`: Enable clipboard copy (gracefully disabled if unavailable)
- `openpyxl`: Required for Excel export (shows user-friendly error if missing)

## Project Conventions

### Naming
- **Spanish variable/parameter names** throughout (T_H, S_a, xi, zona, suelo, etc.) - align with NCh2369 standard terminology
- UI Labels use Spanish ("Parámetros de Diseño", "Datos Espectrales")
- Comment blocks mark major sections (e.g., "--- SECCIÓN 1: PANEL DE ENTRADA")

### Input Validation
- Soil type "F" triggers warning: requires site-specific study (not automatically calculated)
- No direct exception handling for invalid numeric inputs - rely on Tkinter's DoubleVar validation
- DataFrame/array operations assume valid float inputs

### Error Handling
- Try/except wrapper in `calcular_espectro()` catches all computation errors
- `messagebox` used for user-facing errors and warnings
- Dependencies logged gracefully but don't block app start

## Testing & Development Workflow

### Run Application
```powershell
python interfaz.py
```

### Dependencies
Install with: `pip install pandas numpy matplotlib openpyxl`
Optional: `pip install pywin32 Pillow` for clipboard features

### Common Modifications
- **Update soil parameters**: Edit the `parametros_suelo` dictionary in `calcular_espectro()` (6 nested dicts)
- **Change seismic zone coefficients**: Modify `A0` dictionary (maps zone 1-3 to acceleration values)
- **Adjust UI layout**: Grid-based layout in `_setup_ui()` using ttk widgets
- **Spectrum formula changes**: Update numpy array calculations in `calcular_espectro()` middle section

### Debugging Tips
- Print intermediate variables (T_H, S_a_TH, R_star) before plotting
- Check `self.data_cache` after calculation to verify DataFrame contents
- Use `self.tree.get_children()` to inspect Treeview data without recalculating
- Matplotlib annotations fail silently if T_H_in > max(T_H) - validate input range

## Known Limitations & Notes
- Single-file architecture: 500+ lines in one class (refactor into modules if adding major features)
- Hard-coded 301-point period array (0-3s): modify `np.linspace(0, 3, 301)` if different range needed
- Clipboard copy only works on Windows (win32clipboard dependency)
- No input persistence: parameters reset on app restart (could add .json config file)
