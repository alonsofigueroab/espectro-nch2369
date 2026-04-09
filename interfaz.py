import sys
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import numpy as np
import io

logging.basicConfig(level=logging.INFO)

HAS_CLIPBOARD = False

if sys.platform == "win32":
    try:
        import win32clipboard
        from PIL import Image
        HAS_CLIPBOARD = True
    except ImportError as e:
        logging.warning(f"Error al cargar librerías de portapapeles en Windows. Error: {e}")
        HAS_CLIPBOARD = False

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

class EspectroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Generador de Espectro NCh2369:25 - V1.5")
        self.root.geometry("1024x768")
        
        # Variables de control
        self.categoria_var = tk.StringVar()
        self.zona_var = tk.StringVar()
        self.suelo_var = tk.StringVar()
        self.r_var = tk.DoubleVar(value=3.0)
        self.xi_var = tk.DoubleVar(value=0.03)
        self.check_th_var = tk.BooleanVar(value=False)
        self.T_H_in_var = tk.DoubleVar()
        self.T_star_var= tk.DoubleVar(value=1.0)
        
        self._setup_ui()
        
    def _setup_ui(self):
        # --- SECCIÓN 1: PANEL DE ENTRADA (Izquierda) ---
        input_frame = ttk.LabelFrame(self.root, text="Parámetros de Diseño")
        input_frame.pack(side="left", fill="y", padx=10, pady=10)
        
        # Categoría de Ocupación y Coeficiente de iMportancia
        ttk.Label(input_frame, text="Categoría de Ocupación:").grid(row=0, column=0, sticky="w", pady=5)
        combo_categoria = ttk.Combobox(input_frame, textvariable=self.categoria_var, state="readonly")
        combo_categoria['values'] = ("I", "II", "III", "IV")
        combo_categoria.current(1) # Default II
        combo_categoria.grid(row=0, column=1, pady=5)
        
        # Zona Sísmica
        ttk.Label(input_frame, text="Zona Sísmica:").grid(row=1, column=0, sticky="w", pady=5)
        combo_zona = ttk.Combobox(input_frame, textvariable=self.zona_var, state="readonly")
        combo_zona['values'] = ("Zona 1", "Zona 2", "Zona 3")
        combo_zona.current(2) # Default Zona 3
        combo_zona.grid(row=1, column=1, pady=5)
        
        # Tipo de Suelo
        ttk.Label(input_frame, text="Tipo de Suelo:").grid(row=2, column=0, sticky="w", pady=5)
        combo_suelo = ttk.Combobox(input_frame, textvariable=self.suelo_var, state="readonly")
        combo_suelo['values'] = ("A", "B", "C", "D", "E", "F")
        combo_suelo.current(2) # Default Suelo C
        combo_suelo.grid(row=2, column=1, pady=5)
        
        # Factor de modificacion de la respuesta R
        ttk.Label(input_frame, text="Factor R:").grid(row=3, column=0, sticky="w", pady=5)
        entry_r = ttk.Entry(input_frame, textvariable=self.r_var)
        entry_r.grid(row=3, column=1, pady=5)
        
        # Razón de Amortiguamiento ξ
        ttk.Label(input_frame, text="Razón de Amortiguamiento ξ:").grid(row=4, column=0, sticky="w", pady=5)
        entry_xi = ttk.Entry(input_frame, textvariable=self.xi_var)
        entry_xi.grid(row=4, column=1, pady=5)
        
        # Periodo de vibración del modo considerado horizontal T_H
        self.chk_th = ttk.Checkbutton(input_frame, text="Periodo de vibración en la horizontal TH:", variable=self.check_th_var, command=self._toggle_th)
        self.chk_th.grid(row=5, column=0, sticky="w", pady=5)
        self.entry_T_H = ttk.Entry(input_frame, textvariable=self.T_H_in_var, state="disabled")
        self.entry_T_H.grid(row=5, column=1, pady=5)
        
        # Periodo fundamental en la dirección horizontal T*
        ttk.Label(input_frame, text="Periodo Fundamental T*:").grid(row=6, column=0, sticky="w", pady=5)
        entry_Tstar = ttk.Entry(input_frame, textvariable=self.T_star_var)
        entry_Tstar.grid(row=6, column=1, pady=5)
        

        # Botones de Acción
        btn_calc = ttk.Button(input_frame, text="Calcular Espectro", command=self.calcular_espectro)
        btn_calc.grid(row=7, column=0, columnspan=2, pady=20, sticky="ew")
        btn_export = ttk.Button(input_frame, text="Exportar a Excel", command=self.exportar_datos)
        btn_export.grid(row=8, column=0, columnspan=2, pady=5, sticky="ew")
        btn_copy = ttk.Button(input_frame, text="Copiar Gráfico", command=self.copiar_grafico)
        btn_copy.grid(row=9, column=0, columnspan=2, pady=5, sticky="ew")
        
        # Información Personal
        ttk.Separator(input_frame, orient='horizontal').grid(row=10, column=0, columnspan=2, sticky="ew", pady=(20, 5))
        lbl_info = ttk.Label(input_frame, text="Desarrollado por:\nAlonso Figueroa Bustos\nIngeniero Civil Estructural\n", justify="center", foreground="gray")
        lbl_info.grid(row=11, column=0, columnspan=2, pady=5)

# --- PANEL DERECHO (CONTENEDOR PRINCIPAL) ---
        right_panel = tk.Frame(self.root)
        right_panel.pack(side="right", fill="both", expand=True, padx=10, pady=10)

        # 1. ÁREA DEL GRÁFICO (Arriba)
        # Creamos la Figura de Matplotlib (no usar pyplot directamete para evitar conflictos de hilos)
        self.fig = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_title("Espectro Elástico de Aceleraciones")
        self.ax.set_xlabel("Periodo T [s]")
        self.ax.set_ylabel("Aceleración Sa [g]")
        self.ax.grid(True, linestyle='--', alpha=0.6)

        # Canvas: El widget de Tkinter que contiene la figura
        graph_frame = ttk.LabelFrame(right_panel, text="Gráfico de Espectro")
        graph_frame.pack(side="top", fill="both", expand=True) # expand=True para que ocupe más espacio
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=graph_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

        # Toolbar: Barra de herramientas para Zoom/Pan (Vital para ingeniería)
        toolbar = NavigationToolbar2Tk(self.canvas, graph_frame)
        toolbar.update()
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

        # 2. ÁREA DE RESULTADOS (Abajo)
        results_frame = ttk.Frame(right_panel)
        results_frame.pack(side="bottom", fill="x", expand=False, pady=(10, 0))
        
        self.notebook = ttk.Notebook(results_frame)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: Datos Espectrales
        tab_spectrum = ttk.Frame(self.notebook)
        self.notebook.add(tab_spectrum, text="Datos Espectrales")
        
        columns = ("periodo", "aceleracion")
        self.tree = ttk.Treeview(tab_spectrum, columns=columns, show="headings", height=8)
        self.tree.heading("periodo", text="Periodo T [s]")
        self.tree.heading("aceleracion", text="Sa [g]")
        
        scrollbar = ttk.Scrollbar(tab_spectrum, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Tab 2: Parámetros Calculados
        tab_params = ttk.Frame(self.notebook)
        self.notebook.add(tab_params, text="Parámetros Calculados")
        
        columns_p = ("parametro", "valor", "unidad")
        self.tree_params = ttk.Treeview(tab_params, columns=columns_p, show="headings", height=8)
        self.tree_params.heading("parametro", text="Parámetro")
        self.tree_params.heading("valor", text="Valor")
        self.tree_params.heading("unidad", text="Unidad")
        
        self.tree_params.column("parametro", width=250)
        self.tree_params.column("valor", width=100)
        self.tree_params.column("unidad", width=80)
        
        scrollbar_p = ttk.Scrollbar(tab_params, orient=tk.VERTICAL, command=self.tree_params.yview)
        self.tree_params.configure(yscroll=scrollbar_p.set)
        
        self.tree_params.pack(side="left", fill="both", expand=True)
        scrollbar_p.pack(side="right", fill="y")

    def _toggle_th(self):
        if self.check_th_var.get():
            self.entry_T_H.config(state="normal")
        else:
            self.entry_T_H.config(state="disabled")

    def calcular_espectro(self):
        try:
            cat = self.categoria_var.get()
            zona = self.zona_var.get()
            suelo = self.suelo_var.get()
            R = self.r_var.get()
            xi = self.xi_var.get()
            
            # --- Lógica de cálculo ---
            T_H = np.linspace(0, 3, 301) 
            
            # Coeficiente de importancia
            cats = {"I": 0.8, "II": 1.0, "III": 1.2, "IV": 1.2}
            I = cats[cat]
            
            # Parámetros del suelo
            parametros_suelo = {
            "A": {"S": 0.90, "r": 4.50, "T_0": 0.15, "p": 1.85, "q": 3.00, "T1": 0.15},
            "B": {"S": 1.00, "r": 4.50, "T_0": 0.30, "p": 1.60, "q": 3.00, "T1": 0.27},
            "C": {"S": 1.05, "r": 4.50, "T_0": 0.40, "p": 1.50, "q": 3.00, "T1": 0.35},
            "D": {"S": 1.00, "r": 3.50, "T_0": 0.60, "p": 1.00, "q": 2.50, "T1": 0.41},
            "E": {"S": 1.00, "r": 3.00, "T_0": 1.20, "p": 1.00, "q": 2.70, "T1": 0.79},            # ... (dentro de calcular_espectro)
            }
            
            if suelo == "F":
                messagebox.showwarning("Atención", "El Suelo Tipo F requiere un estudio especial de sitio (NCh2369).")
                return
            
            S, r, T_0, p, q, T1 = parametros_suelo[suelo].values()
            
            # Aceleración efectiva máxima, y de referencia, del suelo
            A0 = {1: 0.2, 2: 0.3, 3: 0.4}
            A_0 = A0[int(zona[-1])]
            A_r = 1.4 *A_0
            
            # Espectro de Referencia
            S_aH_TH = np.zeros(len(T_H))
            for i in range(len(T_H)):
                S_aH_TH[i] = A_r * S * ((1 + r * (T_H[i] / T_0) ** p) / (1 + (T_H[i] / T_0) ** q))
            
            # Espectro de Diseño
            C_r = 0.16 *R
            T_star = self.T_star_var.get()
            if R ==1:
                R_star = 1
            elif R !=1 and T_star >= C_r *T1:
                R_star = R
            elif R !=1 and T_star < C_r *T1:
                R_star = 1.5 + (R + 1.5) * T_star / (C_r * T1)
            
            S_a_TH = I * S_aH_TH/R_star * (0.05 / xi) ** 0.4
            
            if suelo == "A" or suelo == "B" or suelo == "C":
                C_v = 1.2 *I *A_r *S
            elif suelo == "D":
                C_v = 1.1 *I *A_r *S
            elif suelo == "E":
                C_v = I *A_r *S
            
            
            # Coeficiente sísmico mínimo
            C_min = 0.25 *I *A_r *S
            
            # Coeficiente sísmico máximo
            C_max = ( 2.75 *I *A_r *S ) / ( (R+1) ) * (0.05/xi)**0.4
            
            # Coeficiente sísmico adoptado
            C_h = max(C_min, min(C_max, max(S_a_TH)))
            
            S_a_TH_plot = np.maximum(np.minimum(S_a_TH, C_h), C_min)
            
            
            
            # --- ACTUALIZACIÓN DE DATOS (TABLA) ---
            self.tree.delete(*self.tree.get_children())
            self.data_cache = pd.DataFrame({'T [s]': T_H, 'Sa [g]': S_a_TH})
            for t, sa in zip(T_H, S_a_TH):
                self.tree.insert("", tk.END, values=(f"{t:.3f}", f"{sa:.4f}"))
            
            # --- ACTUALIZACIÓN DE PARÁMETROS ---
            self.tree_params.delete(*self.tree_params.get_children())
            params_data = [
                ("Categoría de Ocupación", cat, "-"),
                ("Coeficiente de Importancia (I)", f"{I:.2f}", "-"),
                ("Zona Sísmica", zona, "-"),
                ("Aceleración Efectiva (A0)", f"{A_0:.2f}", "g"),
                ("Aceleración de Referencia (Ar)", f"{A_r:.2f}", "g"),
                ("Tipo de Suelo", suelo, "-"),
                ("Parámetro S", f"{S:.2f}", "-"),
                ("Parámetro T0", f"{T_0:.2f}", "s"),
                ("Parámetro T1", f"{T1:.2f}", "s"),
                ("Factor R", f"{R:.2f}", "-"),
                ("Amortiguamiento (xi)", f"{xi:.3f}", "-"),
                ("Periodo T*", f"{T_star:.2f}", "s"),
                ("Factor R*", f"{R_star:.2f}", "-"),
                ("Coef. Cmin", f"{C_min:.3f}", "-"),
                ("Coef. Cmax", f"{C_max:.3f}", "-"),
            ]
            
            
            for p in params_data:
                self.tree_params.insert("", tk.END, values=p)
            
            # --- ACTUALIZACIÓN DE GRÁFICO (MATPLOTLIB) ---
            # 1. LIMPIEZA PREVIA (Fundamental en Tkinter)
            self.ax.clear()

            # 2. CÁLCULO DE MÁXIMOS (Lógica de numpy se mantiene igual)
            # Asumiendo que T_H y S_a_TH son arrays de numpy ya calculados
            
            x_max = T_H[S_a_TH_plot.argmax()]
            y_max = S_a_TH_plot[S_a_TH_plot.argmax()]

            # 3. PLOTEO (Usando self.ax en lugar de plt)
            # Nota: No usamos plt.figure() porque la figura ya existe en la GUI
            
            # Líneas horizontales (Cmin y Cmax)
            self.ax.axhline(y=C_min, color='r', linestyle='--', label=rf'$C_{{min}} = {C_min:.2f}$')
            self.ax.axhline(y=C_max, color='b', linestyle='--', label=rf'$C_{{max}} = {C_max:.2f}$')
            self.ax.axhline(y=C_v, color='g', linestyle=':', label=rf'$C_{{v}} = {C_v:.2f}$')
            
            # Curva sin truncar (Fondo)
            self.ax.plot(T_H, S_a_TH, color='gray', linestyle='--', linewidth=1.5, alpha=0.7)
            
            # Curva principal
            self.ax.plot(T_H, S_a_TH_plot, label=r'$S_{aH}$ (Diseño)', color='black', linewidth=2)
            self.ax.fill_between(T_H, C_min, S_a_TH_plot, color='skyblue', alpha=0.2)
            
            # Grilla
            self.ax.grid(visible=True, which='major', linestyle='-', linewidth=0.5, color='gray', alpha=0.3)

            # 4. ANOTACIONES (Traducido a self.ax)
            # Descomenté el código para que sea funcional si decides usarlo
            T_H_in = self.T_H_in_var.get()
            C_TH_in = S_a_TH_plot[np.argmin(np.abs(T_H - T_H_in))] if T_H_in > 0 else 0
            if T_H_in > 0:
                idx = np.argmin(np.abs(T_H - T_H_in))
                self.ax.scatter(T_H_in, S_a_TH_plot[idx], color='black', zorder=5)
                
                # Determine arrow direction based on position relative to peak
                y_max_val = np.max(S_a_TH_plot)
                if C_TH_in > 0.6 * y_max_val:
                    xytext_pos = (30, -30) # Text below, arrow points up
                else:
                    xytext_pos = (30, 30)  # Text above, arrow points down
                self.ax.annotate(
                    rf'$C_{{T_{{H}}}} = {C_TH_in:.2f}$',
                    xy=(T_H_in, C_TH_in),
                    xytext=xytext_pos,
                    textcoords='offset points',
                    arrowprops=dict(facecolor='red', shrink=0.05),
                    horizontalalignment='left', 
                    fontsize=10, 
                    color='black'
                )

            # 5. ETIQUETAS Y TÍTULOS (Usando set_*)
            self.ax.set_xlabel(r'Período $T_H$ [s]')
            self.ax.set_ylabel(r'Aceleración espectral $S_{aH}$ [g]')
            self.ax.set_title(r'Espectro $S_{aH}$ - NCh 2369:2025') # Asumo año actualizado según tu input
            
            self.ax.legend()

            # 6. REFRESCO FINAL (Obligatorio en Tkinter)
            self.canvas.draw()
                
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def exportar_datos(self):
        if not hasattr(self, 'data_cache'):
            messagebox.showwarning("Advertencia", "No hay datos para exportar. Calcule el espectro primero.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Archivos de Excel", "*.xlsx"), ("Todos los archivos", "*.*")],
            title="Guardar resultados"
        )

        if not file_path:
            return

        try:
            import openpyxl
            from openpyxl.drawing.image import Image as XLImage

            # 1. Recuperar parámetros desde la tabla de la interfaz (Treeview)
            params_data = []
            for item in self.tree_params.get_children():
                params_data.append(self.tree_params.item(item)['values'])
            
            df_params = pd.DataFrame(params_data, columns=["Parámetro", "Valor", "Unidad"])

            # 2. Guardar en Excel con múltiples hojas
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # Hoja 1: Resumen (Tabla + Gráfico)
                df_params.to_excel(writer, sheet_name='Resumen', index=False, startrow=0, startcol=0)
                
                # Hoja 2: Datos de la curva
                self.data_cache.to_excel(writer, sheet_name='Datos Curva', index=False)
                
                # 3. Insertar Gráfico en Hoja 1
                workbook = writer.book
                worksheet = writer.sheets['Resumen']
                
                # Generar imagen desde la figura de Matplotlib
                img_buffer = io.BytesIO()
                self.fig.savefig(img_buffer, format='png', dpi=100, facecolor='w', bbox_inches='tight')
                img_buffer.seek(0)
                
                # Crear objeto imagen de openpyxl
                img = XLImage(img_buffer)
                
                # Insertar imagen desplazada (Columna E)
                worksheet.add_image(img, 'E2')
            
            messagebox.showinfo("Exportar", "Datos exportados exitosamente.")
            
        except ImportError:
            messagebox.showerror("Error", "Se requiere la librería 'openpyxl' instalada.\nEjecute: pip install openpyxl")
        except Exception as e:
            messagebox.showerror("Error de Exportación", f"No se pudo guardar el archivo.\nError: {e}")

    def copiar_grafico(self):
        if not HAS_CLIPBOARD:
            messagebox.showwarning("Faltan dependencias", "Para copiar al portapapeles se requieren las librerías 'pywin32' y 'Pillow'.\n\nInstale con: pip install pywin32 Pillow")
            return

        try:
            # Guardar la figura en un buffer en memoria
            buf = io.BytesIO()
            self.fig.savefig(buf, format='png', facecolor='w')
            buf.seek(0)
            
            # Abrir con PIL y convertir a formato compatible con Windows (DIB)
            img = Image.open(buf)
            output = io.BytesIO()
            img.convert("RGB").save(output, "BMP")
            data = output.getvalue()[14:] # Eliminar cabecera BMP (14 bytes) para obtener DIB
            output.close()
            
            # Copiar al portapapeles
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            win32clipboard.CloseClipboard()
            
            messagebox.showinfo("Éxito", "Gráfico copiado al portapapeles.")
            
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo copiar el gráfico:\n{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = EspectroApp(root)
    root.mainloop()