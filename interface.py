import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from airline import (
    LoadAirlineFromFolder,
    LoadCosts,
    AssignAircraftsA,
    AssignAircraftsB,
    AssignAircraftsC,
    CalculateProfit,
    ExportAircraftPlanPDF,
    CountFlightsPerHour,
    FormatAssignments,
    GetAirportCoordinates,
    SetAircraftStatus
)

# Variables globales de estado
current_airline = None
current_costs = LoadCosts("costs.txt")
custom_fees = {}
current_assignments = []
current_unassigned = []
current_algorithm = "Ninguno"
current_algo_code = "C"
current_view = "MAP"  # "MAP" o "HOURS"
grounded_aircrafts = []  # Lista de matrículas marcadas en mantenimiento


def load_airline_data(folder_path, variant):
    global current_airline, custom_fees, grounded_aircrafts
    try:
        current_airline = LoadAirlineFromFolder(folder_path, position_variant=variant)
        grounded_aircrafts = []
        custom_fees = {}
        for ap in current_airline.airports:
            custom_fees[ap.code] = ap.fee

        update_status_bar()
        run_algorithm_c()
    except Exception as error:
        messagebox.showerror("Error al cargar", f"No se pudo cargar la carpeta:\n{error}")


def update_status_bar():
    if current_airline is None:
        return
    operative_count = len(current_airline.fleet) - len(grounded_aircrafts)
    status_label.config(
        text=f"Aerolínea '{current_airline.name}' | Flota operativa: {operative_count}/{len(current_airline.fleet)} aviones | "
             f"En mantenimiento (AOG): {len(grounded_aircrafts)} | Vuelos: {len(current_airline.operations)}"
    )


def select_folder():
    folder = filedialog.askdirectory(title="Selecciona la carpeta de la aerolínea (ej. OY o BA)")
    if folder:
        load_airline_data(folder, pos_var.get())


def execute_algorithm(algo_name):
    global current_airline, current_assignments, current_unassigned, current_algorithm, current_algo_code

    if current_airline is None:
        messagebox.showwarning("Aviso", "Primero carga una carpeta de aerolínea.")
        return

    current_algo_code = algo_name

    # Recargar posiciones iniciales según A o B, manteniendo el estado de mantenimiento
    folder_name = current_airline.name
    if os.path.isdir(folder_name):
        current_airline = LoadAirlineFromFolder(folder_name, position_variant=pos_var.get())
        for cs in grounded_aircrafts:
            SetAircraftStatus(current_airline, cs, "MAINTENANCE")

    if algo_name == "A":
        assigned, unassigned = AssignAircraftsA(current_airline)
        current_algorithm = "Algoritmo A"
    elif algo_name == "B":
        assigned, unassigned = AssignAircraftsB(current_airline)
        current_algorithm = "Algoritmo B"
    else:
        assigned, unassigned = AssignAircraftsC(current_airline)
        current_algorithm = "Algoritmo C (Retrasos)"

    current_assignments = FormatAssignments(assigned)
    current_unassigned = unassigned

    update_status_bar()
    refresh_table()
    refresh_summary()
    refresh_visual_panel()


def run_algorithm_a():
    execute_algorithm("A")


def run_algorithm_b():
    execute_algorithm("B")


def run_algorithm_c():
    execute_algorithm("C")


def refresh_table():
    for row in tree.get_children():
        tree.delete(row)

    for i in range(len(current_assignments)):
        rec = current_assignments[i]
        fl = rec["flight"]
        ac = rec["aircraft"]
        delay_str = f"+{rec['delay']} min" if rec["delay"] > 0 else "0 min"
        row_tag = "evenrow" if i % 2 == 0 else "oddrow"

        tree.insert("", tk.END, values=(
            fl.ID,
            f"{fl.DepartureAirport} -> {fl.ArrivalAirport}",
            f"{fl.DepartureTime}-{fl.ArrivalTime}",
            f"{rec['new_dep']}-{rec['new_arr']}",
            delay_str,
            fl.Passangers,
            ac.callsign,
            ac.type
        ), tags=(row_tag,))


def refresh_summary():
    fin = CalculateProfit(current_airline, current_assignments, current_costs, custom_fees)

    delayed_count = 0
    for rec in current_assignments:
        if rec["delay"] > 0:
            delayed_count += 1

    aog_text = ", ".join(grounded_aircrafts) if len(grounded_aircrafts) > 0 else "Ninguno"

    text = (
        f"=== RESULTADOS: {current_algorithm} ===\n"
        f"Vuelos asignados:    {fin['flights_count']} / {len(current_airline.operations)}\n"
        f"Vuelos sin asignar:  {len(current_unassigned)}\n"
        f"Vuelos retrasados:   {delayed_count}\n"
        f"Aviones averiados:   {aog_text}\n"
        f"-----------------------------------------\n"
        f"Ingresos billetes:   {fin['revenue']:,.2f} €\n"
        f"Coste tripulación:  -{fin['salary_cost']:,.2f} €\n"
        f"Coste combustible:  -{fin['fuel_cost']:,.2f} €\n"
        f"Tasas aeropuerto:   -{fin['airport_fees']:,.2f} €\n"
        f"-----------------------------------------\n"
        f"BENEFICIO NETO:      {fin['net_profit']:,.2f} €\n"
    )
    summary_text.delete("1.0", tk.END)
    summary_text.insert(tk.END, text)


def refresh_visual_panel():
    if current_view == "MAP":
        draw_route_map()
    else:
        draw_hourly_chart()


def switch_to_map():
    global current_view
    current_view = "MAP"
    if current_airline is not None:
        draw_route_map()


def switch_to_hours():
    global current_view
    current_view = "HOURS"
    if current_airline is not None:
        draw_hourly_chart()


def draw_route_map():
    for widget in chart_frame.winfo_children():
        widget.destroy()

    fig, ax = plt.subplots(figsize=(4.8, 3.3), dpi=95)
    fig.patch.set_facecolor("#fffcfe")
    ax.set_facecolor("#f0f7ff")  # Azul cielo pastel muy suave

    # 1. Dibujar todos los aeropuertos como puntos lavanda oscuro
    for ap in current_airline.airports:
        ax.scatter(ap.longitude, ap.latitude, color="#7c6ba0", s=38, zorder=4)
        ax.text(ap.longitude + 0.6, ap.latitude + 0.4, ap.code, fontsize=8, fontweight="bold", color="#4a4458", zorder=5)

    # 2. Dibujar las rutas asignadas (verde menta = puntual, coral pastel = retrasado)
    plotted_punctual = False
    plotted_delayed = False

    for rec in current_assignments:
        fl = rec["flight"]
        dep_coords = GetAirportCoordinates(current_airline, fl.DepartureAirport)
        arr_coords = GetAirportCoordinates(current_airline, fl.ArrivalAirport)

        if dep_coords is not None and arr_coords is not None:
            x_vals = [dep_coords[0], arr_coords[0]]
            y_vals = [dep_coords[1], arr_coords[1]]

            if rec["delay"] > 0:
                label = "Retrasado (Alg. C)" if not plotted_delayed else ""
                ax.plot(x_vals, y_vals, color="#f28b82", linestyle="--", linewidth=1.7, alpha=0.9, label=label, zorder=3)
                plotted_delayed = True
            else:
                label = "Puntual" if not plotted_punctual else ""
                ax.plot(x_vals, y_vals, color="#5bb98c", linestyle="-", linewidth=1.4, alpha=0.85, label=label, zorder=2)
                plotted_punctual = True

    ax.set_title(f"Mapa de Rutas ({current_algorithm})", fontsize=10, fontweight="bold", color="#4a4458")
    ax.set_xlabel("Longitud", fontsize=8, color="#6e687e")
    ax.set_ylabel("Latitud", fontsize=8, color="#6e687e")
    ax.grid(True, linestyle=":", alpha=0.6, color="#cbd5e1")
    ax.tick_params(labelsize=8, colors="#6e687e")
    if plotted_punctual or plotted_delayed:
        ax.legend(loc="lower left", fontsize=8, facecolor="#ffffff", edgecolor="#e2d9f3")

    fig.tight_layout()
    canvas = FigureCanvasTkAgg(fig, master=chart_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    plt.close(fig)


def draw_hourly_chart():
    for widget in chart_frame.winfo_children():
        widget.destroy()

    counts = CountFlightsPerHour(current_airline.operations)
    fig, ax = plt.subplots(figsize=(4.8, 3.3), dpi=95)
    fig.patch.set_facecolor("#fffcfe")
    ax.set_facecolor("#faf8ff")

    # Barras en lila pastel con borde suave
    ax.bar(range(24), counts, color="#b8a9e8", edgecolor="#8b78c9", linewidth=0.9)
    ax.set_title("Vuelos activos por hora del día", fontsize=10, fontweight="bold", color="#4a4458")
    ax.set_xlabel("Hora (0-23h)", fontsize=8, color="#6e687e")
    ax.set_ylabel("Nº Vuelos", fontsize=8, color="#6e687e")
    ax.set_xticks(range(0, 24, 3))
    ax.grid(axis="y", linestyle=":", alpha=0.6, color="#dcd6f7")
    ax.tick_params(labelsize=8, colors="#6e687e")
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=chart_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    plt.close(fig)


def open_maintenance_window():
    if current_airline is None:
        messagebox.showwarning("Aviso", "Primero carga una carpeta de aerolínea.")
        return

    win = tk.Toplevel(root)
    win.title("Gestión de Incidencias / Mantenimiento (AOG)")
    win.geometry("390x370")
    win.configure(bg="#fffcfe")

    tk.Label(
        win, text="Marca los aviones AVERIADOS (fuera de servicio):",
        bg="#fffcfe", fg="#4a4458", font=("Arial", 10, "bold"), pady=12
    ).pack()

    check_vars = {}
    for ac in current_airline.fleet:
        is_broken = ac.callsign in grounded_aircrafts
        var = tk.BooleanVar(value=is_broken)
        check_vars[ac.callsign] = var

        chk = tk.Checkbutton(
            win,
            text=f"{ac.callsign} ({ac.type} - {ac.capacity} pax) | Base: {ac.location}",
            variable=var, bg="#fffcfe", fg="#4a4458", selectcolor="#f5e6e8",
            activebackground="#fffcfe", anchor="w", font=("Arial", 10)
        )
        chk.pack(fill=tk.X, padx=22, pady=3)

    def apply_maintenance():
        global grounded_aircrafts
        grounded_aircrafts = []
        for cs, var in check_vars.items():
            if var.get():
                grounded_aircrafts.append(cs)
        win.destroy()
        execute_algorithm(current_algo_code)

    tk.Button(
        win, text="Aplicar y Reasignar Flota", command=apply_maintenance,
        bg="#f4a2a8", fg="#4a2529", activebackground="#ee8b92",
        font=("Arial", 10, "bold"), relief=tk.FLAT, padx=14, pady=6
    ).pack(pady=16)


def show_economic_summary():
    if current_airline is None:
        return

    a_asg, _ = AssignAircraftsA(current_airline)
    b_asg, _ = AssignAircraftsB(current_airline)
    c_asg, _ = AssignAircraftsC(current_airline)

    fa = CalculateProfit(current_airline, a_asg, current_costs, custom_fees)
    fb = CalculateProfit(current_airline, b_asg, current_costs, custom_fees)
    fc = CalculateProfit(current_airline, c_asg, current_costs, custom_fees)

    msg = (
        f"COMPARATIVA ECONÓMICA ({current_airline.name})\n\n"
        f"• Algoritmo A ({fa['flights_count']} vuelos):  {fa['net_profit']:,.2f} €\n"
        f"• Algoritmo B ({fb['flights_count']} vuelos):  {fb['net_profit']:,.2f} €\n"
        f"• Algoritmo C ({fc['flights_count']} vuelos):  {fc['net_profit']:,.2f} €\n"
    )
    messagebox.showinfo("Balance Económico Comparativo", msg)


def edit_costs_dialog():
    ticket = simpledialog.askfloat("Editar Costes", "Precio del billete (€):", initialvalue=current_costs["TICKET"])
    if ticket is not None:
        current_costs["TICKET"] = ticket

    salary = simpledialog.askfloat("Editar Costes", "Salario tripulación por vuelo (€):", initialvalue=current_costs["SALARY"])
    if salary is not None:
        current_costs["SALARY"] = salary

    fuel = simpledialog.askfloat("Editar Costes", "Coste combustible por minuto (€):", initialvalue=current_costs["FUELPERMINUTE"])
    if fuel is not None:
        current_costs["FUELPERMINUTE"] = fuel

    if current_airline is not None:
        refresh_summary()


def export_pdf_dialog():
    if current_airline is None or len(current_assignments) == 0:
        messagebox.showwarning("Aviso", "Ejecuta primero un algoritmo con vuelos asignados.")
        return

    callsigns = []
    for rec in current_assignments:
        cs = rec["aircraft"].callsign
        if cs not in callsigns:
            callsigns.append(cs)
    callsigns.sort()

    chosen = simpledialog.askstring(
        "Exportar Plan PDF",
        f"Aviones con vuelos asignados:\n{', '.join(callsigns)}\n\nEscribe la matrícula (Callsign) del avión:",
        initialvalue=callsigns[0]
    )
    if not chosen:
        return

    chosen = chosen.strip().upper()
    pdf_path = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF files", "*.pdf")],
        initialfile=f"Plan_{current_airline.name}_{chosen}.pdf"
    )
    if pdf_path:
        ok, msg = ExportAircraftPlanPDF(
            current_airline, chosen, current_assignments,
            current_algorithm, current_costs, custom_fees, pdf_path
        )
        if ok:
            messagebox.showinfo("PDF Exportado", msg)
        else:
            messagebox.showerror("Error PDF", msg)


# --- CONSTRUCCIÓN DE LA VENTANA PRINCIPAL (PALETA PASTEL) ---
root = tk.Tk()
root.title("Airline Fleet & Operations Management - Versión 4")
root.geometry("1240x760")
root.configure(bg="#f7f4fb")  # Fondo general lavanda súper clarito

# Estilo pastel para la tabla (Treeview)
style = ttk.Style()
style.theme_use("clam")
style.configure(
    "Treeview",
    background="#ffffff",
    foreground="#4a4458",
    rowheight=25,
    fieldbackground="#ffffff",
    bordercolor="#e6dff5",
    font=("Arial", 10)
)
style.configure(
    "Treeview.Heading",
    background="#e4dcf7",
    foreground="#3f3756",
    relief="flat",
    font=("Arial", 10, "bold")
)
style.map("Treeview", background=[("selected", "#d5c7f7")], foreground=[("selected", "#2d2544")])

# Barra superior de controles (Lavanda pastel)
top_frame = tk.Frame(root, bg="#dcd3f2", pady=11, padx=14)
top_frame.pack(fill=tk.X)

tk.Label(
    top_frame, text="GESTIÓN DE AEROLÍNEA (V4)",
    fg="#3f3756", bg="#dcd3f2", font=("Arial", 12, "bold")
).pack(side=tk.LEFT, padx=(0, 14))

tk.Button(
    top_frame, text="Cargar Carpeta...", command=select_folder,
    bg="#bde0fe", fg="#26466d", activebackground="#a2d2ff",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=3)

pos_var = tk.StringVar(value="A")
tk.Label(top_frame, text="Pos:", fg="#3f3756", bg="#dcd3f2", font=("Arial", 9, "bold")).pack(side=tk.LEFT, padx=(8, 2))
ttk.Combobox(
    top_frame, textvariable=pos_var, values=["A", "B"], width=2, state="readonly"
).pack(side=tk.LEFT, padx=2)

tk.Button(
    top_frame, text="Alg. A", command=run_algorithm_a,
    bg="#c7f0db", fg="#234d38", activebackground="#b0e8cb",
    font=("Arial", 9), relief=tk.FLAT, padx=8, pady=4
).pack(side=tk.LEFT, padx=(10, 2))

tk.Button(
    top_frame, text="Alg. B", command=run_algorithm_b,
    bg="#c7f0db", fg="#234d38", activebackground="#b0e8cb",
    font=("Arial", 9), relief=tk.FLAT, padx=8, pady=4
).pack(side=tk.LEFT, padx=2)

tk.Button(
    top_frame, text="Alg. C", command=run_algorithm_c,
    bg="#a8e6cf", fg="#1d4431", activebackground="#8edbc0",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=2)

tk.Button(
    top_frame, text="Incidencias (AOG)", command=open_maintenance_window,
    bg="#ffcad4", fg="#5c232e", activebackground="#ffb3c1",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=(10, 3))

tk.Button(
    top_frame, text="Balance (€)", command=show_economic_summary,
    bg="#fde4cf", fg="#5e3d1e", activebackground="#fbd3b4",
    font=("Arial", 9), relief=tk.FLAT, padx=8, pady=4
).pack(side=tk.LEFT, padx=3)

tk.Button(
    top_frame, text="Costes", command=edit_costs_dialog,
    bg="#f1e3f3", fg="#4a354f", activebackground="#e4cde8",
    font=("Arial", 9), relief=tk.FLAT, padx=8, pady=4
).pack(side=tk.LEFT, padx=3)

tk.Button(
    top_frame, text="Exportar PDF", command=export_pdf_dialog,
    bg="#f4acb7", fg="#4f1c24", activebackground="#ee96a4",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.RIGHT, padx=3)

# Barra de estado (Rosa/Malva pastel suave)
status_label = tk.Label(
    root,
    text="Listo. Carga una carpeta de aerolínea para empezar.",
    bg="#ede7f6", fg="#4a4458", anchor="w", padx=14, pady=5, font=("Arial", 10)
)
status_label.pack(fill=tk.X)

# Panel central dividido
main_pane = tk.PanedWindow(root, orient=tk.HORIZONTAL, bg="#e6dff5", sashwidth=5)
main_pane.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

# Izquierda: Tabla de asignaciones
left_frame = tk.Frame(main_pane, bg="#fffcfe")
main_pane.add(left_frame, width=690)

tk.Label(
    left_frame, text="Asignación de Vuelos y Horarios",
    bg="#fffcfe", fg="#4a4458", font=("Arial", 11, "bold"), pady=8
).pack(anchor="w", padx=12)

cols = ("Vuelo", "Ruta", "Prog.", "Real", "Retraso", "Pax", "Avión", "Modelo")
tree = ttk.Treeview(left_frame, columns=cols, show="headings", height=22)
tree.tag_configure("evenrow", background="#ffffff")
tree.tag_configure("oddrow", background="#f9f6ff")

widths = [65, 95, 95, 95, 65, 45, 80, 90]
for i in range(len(cols)):
    tree.heading(cols[i], text=cols[i])
    tree.column(cols[i], width=widths[i], anchor="center")

scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0), pady=(0, 12))
scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 12), pady=(0, 12))

# Derecha: Resumen económico + Mapa / Gráfico
right_frame = tk.Frame(main_pane, bg="#fffcfe")
main_pane.add(right_frame, width=500)

summary_text = tk.Text(
    right_frame, height=11, bg="#f8f5ff", fg="#4a4458",
    font=("Consolas", 10), relief=tk.FLAT, padx=12, pady=8
)
summary_text.pack(fill=tk.X, padx=12, pady=(12, 6))

# Botones para alternar entre Mapa de Rutas y Gráfico por Horas
view_bar = tk.Frame(right_frame, bg="#fffcfe")
view_bar.pack(fill=tk.X, padx=12, pady=(0, 6))

tk.Button(
    view_bar, text="Mapa de Rutas", command=switch_to_map,
    bg="#bde0fe", fg="#26466d", activebackground="#a2d2ff",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=10, pady=3
).pack(side=tk.LEFT, padx=(0, 6))

tk.Button(
    view_bar, text="Gráfico por Horas", command=switch_to_hours,
    bg="#e4dcf7", fg="#3f3756", activebackground="#d5c7f7",
    font=("Arial", 9, "bold"), relief=tk.FLAT, padx=10, pady=3
).pack(side=tk.LEFT)

chart_frame = tk.Frame(right_frame, bg="#fffcfe")
chart_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

# Cargar carpeta OY por defecto al arrancar
if os.path.isdir("OY"):
    load_airline_data("OY", "A")

root.mainloop()