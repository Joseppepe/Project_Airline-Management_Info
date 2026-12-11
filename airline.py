import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from aircraft import Aircraft, PrintAircraft, SaveAircrafts, LoadAircraftsWithPositions
from flight import Flight, PrintFlight, TimeToMinutes, FlightDuration, LoadFlights
from airport import Airport, PrintAirport, LoadAirports


class Airline:
    def __init__(self, name, fleet, operations, airports=None):
        self.name = name
        self.fleet = fleet
        self.operations = operations
        if airports is not None:
            self.airports = airports
        else:
            self.airports = []


def MinutesToTime(total_minutes):
    total_minutes = int(total_minutes) % (24 * 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}"


def LoadCosts(filename="costs.txt"):
    costs = {
        "TICKET": 120.0,
        "SALARY": 1500.0,
        "FUELPERMINUTE": 18.5
    }
    try:
        with open(filename, "r", encoding="utf-8") as file:
            for line in file:
                parts = line.strip().split()
                if len(parts) >= 2:
                    key = parts[0].upper()
                    if key in costs:
                        try:
                            costs[key] = float(parts[1])
                        except ValueError:
                            continue
    except FileNotFoundError:
        return costs
    return costs


def LoadAirlineFromFolder(folder_path, position_variant="A"):
    airline_name = os.path.basename(os.path.normpath(folder_path))
    ac_file = os.path.join(folder_path, "Aircrafts.txt")
    pos_file = os.path.join(folder_path, f"AircraftInitialPositions_{position_variant.upper()}.txt")
    ops_file = os.path.join(folder_path, "Operations.txt")
    ap_file = os.path.join(folder_path, "Airports.txt")

    fleet = LoadAircraftsWithPositions(ac_file, pos_file)
    operations = LoadFlights(ops_file)
    airports = LoadAirports(ap_file)

    return Airline(airline_name, fleet, operations, airports)


def SetAircraftStatus(airline, callsign, new_status):
    # Cambia el estado de un avión ("OPERATIVE" o "MAINTENANCE")
    for aircraft in airline.fleet:
        if aircraft.callsign == callsign:
            aircraft.status = new_status
            return True
    return False


def GetDepartureMinutes(flight):
    return TimeToMinutes(flight.DepartureTime)


def AssignAircraftsA(airline):
    assigned_flights = []
    unassigned_flights = []
    used_callsigns = []

    for flight in airline.operations:
        assigned = False
        for aircraft in airline.fleet:
            if (aircraft.status == "OPERATIVE" and
                    aircraft.callsign not in used_callsigns and
                    aircraft.location == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers):
                assigned_flights.append((flight, aircraft))
                used_callsigns.append(aircraft.callsign)
                assigned = True
                break

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights


def AssignAircraftsB(airline):
    assigned_flights = []
    unassigned_flights = []

    aircraft_status = {}
    for aircraft in airline.fleet:
        aircraft_status[aircraft.callsign] = {
            "flights_count": 0,
            "current_location": aircraft.location,
            "available_from": 0
        }

    sorted_flights = sorted(airline.operations, key=GetDepartureMinutes)

    for flight in sorted_flights:
        dep_min = TimeToMinutes(flight.DepartureTime)
        arr_min = TimeToMinutes(flight.ArrivalTime)
        if dep_min == -1 or arr_min == -1:
            unassigned_flights.append(flight)
            continue

        if arr_min < dep_min:
            arr_min += 24 * 60

        assigned = False
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]
            if (aircraft.status == "OPERATIVE" and
                    status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):

                assigned_flights.append((flight, aircraft))
                status["flights_count"] += 1
                status["current_location"] = flight.ArrivalAirport
                status["available_from"] = arr_min + 120
                assigned = True
                break

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights


def AssignAircraftsC(airline, max_delay=180):
    assigned_records = []
    unassigned_flights = []

    aircraft_status = {}
    for aircraft in airline.fleet:
        aircraft_status[aircraft.callsign] = {
            "flights_count": 0,
            "current_location": aircraft.location,
            "available_from": 0
        }

    sorted_flights = sorted(airline.operations, key=GetDepartureMinutes)

    for flight in sorted_flights:
        dep_min = TimeToMinutes(flight.DepartureTime)
        duration = FlightDuration(flight)
        if dep_min == -1 or duration == -1:
            unassigned_flights.append(flight)
            continue

        best_aircraft = None
        best_delay = 0

        # 1. Buscar avión operativo que llegue sin retraso
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]
            if (aircraft.status == "OPERATIVE" and
                    status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):
                best_aircraft = aircraft
                best_delay = 0
                break

        # 2. Si no llega a tiempo, buscar avión operativo con menor retraso (<= 180 min)
        if best_aircraft is None:
            min_delay = max_delay + 1
            for aircraft in airline.fleet:
                status = aircraft_status[aircraft.callsign]
                if (aircraft.status == "OPERATIVE" and
                        status["flights_count"] < 2 and
                        status["current_location"] == flight.DepartureAirport and
                        aircraft.capacity >= flight.Passangers):
                    needed_delay = status["available_from"] - dep_min
                    if 0 < needed_delay <= max_delay and needed_delay < min_delay:
                        min_delay = needed_delay
                        best_aircraft = aircraft
                        best_delay = needed_delay

        if best_aircraft is not None:
            actual_dep = dep_min + best_delay
            actual_arr = actual_dep + duration
            status = aircraft_status[best_aircraft.callsign]
            status["flights_count"] += 1
            status["current_location"] = flight.ArrivalAirport
            status["available_from"] = actual_arr + 120

            assigned_records.append({
                "flight": flight,
                "aircraft": best_aircraft,
                "delay": best_delay,
                "new_dep": MinutesToTime(actual_dep),
                "new_arr": MinutesToTime(actual_arr)
            })
        else:
            unassigned_flights.append(flight)

    return assigned_records, unassigned_flights


def FormatAssignments(assigned_items):
    formatted = []
    for item in assigned_items:
        if isinstance(item, dict):
            formatted.append(item)
        else:
            flight, aircraft = item
            formatted.append({
                "flight": flight,
                "aircraft": aircraft,
                "delay": 0,
                "new_dep": flight.DepartureTime,
                "new_arr": flight.ArrivalTime
            })
    return formatted


def GetAirportFee(airline, airport_code, custom_fees=None):
    if custom_fees and airport_code in custom_fees:
        return custom_fees[airport_code]
    for airport in airline.airports:
        if airport.code == airport_code:
            return airport.fee
    return 350.0


def GetAirportCoordinates(airline, airport_code):
    # Devuelve (longitud, latitud) de un aeropuerto o None si no existe
    for airport in airline.airports:
        if airport.code == airport_code:
            return airport.longitude, airport.latitude
    return None


def CalculateProfit(airline, assigned_items, costs=None, custom_fees=None):
    if costs is None:
        costs = LoadCosts()

    records = FormatAssignments(assigned_items)

    total_revenue = 0.0
    total_salary = 0.0
    total_fuel = 0.0
    total_fees = 0.0

    for rec in records:
        flight = rec["flight"]
        duration = max(0, FlightDuration(flight))
        dep_fee = GetAirportFee(airline, flight.DepartureAirport, custom_fees)
        arr_fee = GetAirportFee(airline, flight.ArrivalAirport, custom_fees)

        total_revenue += flight.Passangers * costs["TICKET"]
        total_salary += costs["SALARY"]
        total_fuel += duration * costs["FUELPERMINUTE"]
        total_fees += dep_fee + arr_fee

    total_expenses = total_salary + total_fuel + total_fees
    net_profit = total_revenue - total_expenses

    return {
        "flights_count": len(records),
        "revenue": round(total_revenue, 2),
        "salary_cost": round(total_salary, 2),
        "fuel_cost": round(total_fuel, 2),
        "airport_fees": round(total_fees, 2),
        "total_expenses": round(total_expenses, 2),
        "net_profit": round(net_profit, 2)
    }


def ExportAircraftPlanPDF(airline, aircraft_callsign, assigned_items, algorithm_name, costs, custom_fees, pdf_filename):
    selected_ac = None
    for ac in airline.fleet:
        if ac.callsign == aircraft_callsign:
            selected_ac = ac
            break

    if selected_ac is None:
        return False, "Avión no encontrado en la flota."

    all_records = FormatAssignments(assigned_items)
    records = []
    for rec in all_records:
        if rec["aircraft"].callsign == aircraft_callsign:
            records.append(rec)

    if len(records) == 0:
        return False, f"El avión {aircraft_callsign} no tiene vuelos asignados en {algorithm_name}."

    with PdfPages(pdf_filename) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.patch.set_facecolor("#ffffff")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")

        ax.text(0.08, 0.93, f"PLAN DE VUELO DIARIO - AEROLÍNEA {airline.name}", fontsize=16, fontweight="bold", color="#1e3a8a")
        ax.text(0.08, 0.90, f"Estrategia aplicada: {algorithm_name}", fontsize=11, color="#475569")
        ax.plot([0.08, 0.92], [0.885, 0.885], color="#2563eb", lw=2)

        ax.text(0.08, 0.84, "DATOS DE LA AERONAVE", fontsize=11, fontweight="bold", color="#0f172a")
        ax.text(0.08, 0.81, f"Matrícula (Callsign): {selected_ac.callsign}", fontsize=10, color="#334155")
        ax.text(0.45, 0.81, f"Modelo: {selected_ac.type}", fontsize=10, color="#334155")
        ax.text(0.08, 0.785, f"Capacidad máxima: {selected_ac.capacity} pasajeros", fontsize=10, color="#334155")
        ax.text(0.45, 0.785, f"Base inicial: {selected_ac.location}", fontsize=10, color="#334155")

        ax.text(0.08, 0.73, "ITINERARIO Y OPERACIONES ASIGNADAS", fontsize=11, fontweight="bold", color="#0f172a")
        headers = ["Tramo", "Vuelo", "Ruta", "Horario Prog.", "Horario Real", "Retraso", "Pax", "Beneficio"]
        col_x = [0.08, 0.15, 0.24, 0.38, 0.52, 0.66, 0.75, 0.82]

        y = 0.695
        ax.add_patch(plt.Rectangle((0.075, y - 0.008), 0.85, 0.028, color="#e2e8f0"))
        for i in range(len(headers)):
            ax.text(col_x[i], y, headers[i], fontsize=8.5, fontweight="bold", color="#1e293b")

        y -= 0.032
        ac_rev = 0.0
        ac_cost = 0.0

        for idx in range(len(records)):
            rec = records[idx]
            fl = rec["flight"]
            dur = max(0, FlightDuration(fl))
            dep_fee = GetAirportFee(airline, fl.DepartureAirport, custom_fees)
            arr_fee = GetAirportFee(airline, fl.ArrivalAirport, custom_fees)

            rev = fl.Passangers * costs["TICKET"]
            cost = costs["SALARY"] + dur * costs["FUELPERMINUTE"] + dep_fee + arr_fee
            profit = rev - cost
            ac_rev += rev
            ac_cost += cost

            delay_text = f"+{rec['delay']}m" if rec["delay"] > 0 else "0m"
            row_vals = [
                f"#{idx + 1}",
                fl.ID,
                f"{fl.DepartureAirport}->{fl.ArrivalAirport}",
                f"{fl.DepartureTime}-{fl.ArrivalTime}",
                f"{rec['new_dep']}-{rec['new_arr']}",
                delay_text,
                str(fl.Passangers),
                f"{profit:,.0f} €"
            ]
            for i in range(len(col_x)):
                ax.text(col_x[i], y, row_vals[i], fontsize=8.5, color="#334155")
            y -= 0.028

        y -= 0.03
        ax.plot([0.08, 0.92], [y + 0.015, y + 0.015], color="#cbd5e1", lw=1)
        ax.text(0.08, y - 0.01, "BALANCE ECONÓMICO DE LA AERONAVE", fontsize=11, fontweight="bold", color="#0f172a")
        ax.text(0.08, y - 0.04, f"Ingresos brutos generados: {ac_rev:,.2f} €", fontsize=10, color="#15803d")
        ax.text(0.08, y - 0.065, f"Costes operativos totales (Tripulación + Combustible + Tasas): {ac_cost:,.2f} €", fontsize=10, color="#b91c1c")
        ax.text(0.08, y - 0.095, f"BENEFICIO NETO DEL AVIÓN: {(ac_rev - ac_cost):,.2f} €", fontsize=11, fontweight="bold", color="#1e3a8a")

        pdf.savefig(fig)
        plt.close(fig)

    return True, f"PDF generado correctamente en:\n{pdf_filename}"


def CountFlightsPerHour(flights):
    hours = list(range(24))
    flights_per_hour = [0] * 24
    for flight in flights:
        departure = TimeToMinutes(flight.DepartureTime)
        arrival = TimeToMinutes(flight.ArrivalTime)
        if arrival <= departure:
            arrival += 24 * 60
        for hour in hours:
            start = hour * 60
            end = start + 60
            if departure < end and arrival > start:
                flights_per_hour[hour] += 1
    return flights_per_hour
