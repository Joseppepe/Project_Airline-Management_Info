import os

class Aircraft:
    def __init__(self, callsign, type, capacity, location, status="OPERATIVE"):
        self.callsign = callsign
        self.type = type
        self.capacity = capacity
        self.location = location
        self.status = status

def PrintAircraft(aircraft):
    print("Callsign: ", aircraft.callsign)
    print("Type: ", aircraft.type)
    print("Capacity: ", aircraft.capacity)
    print("Location: ", aircraft.location)
    print("Status: ", aircraft.status)

def LoadAircrafts(filename):
    aircrafts = []
    try:
        with open(filename, "r") as F:
            for line in F:
                parts = line.strip().split()
                if not parts or parts[0].upper() == "CALLSIGN":
                    continue
                if len(parts) == 4:
                    callsign, type, capacity, location = parts
                    if capacity.isdigit():
                        aircrafts.append(Aircraft(callsign, type, int(capacity), location))
                # En caso que no se muestre la ubicación
                elif len(parts) == 3:
                    callsign, type, capacity = parts
                    if capacity.isdigit():
                        aircrafts.append(Aircraft(callsign, type, int(capacity), "UNKNOWN"))
    except FileNotFoundError:
        return []
    return aircrafts

def SaveAircrafts (aircrafts, filename):
    with open(filename, "w") as file:
        file.write("CALLSIGN AC-TYPE SEATS LOCATION\n")
        for aircraft in aircrafts:
            file.write(f"{aircraft.callsign} {aircraft.type} {aircraft.capacity} {aircraft.location}\n")

def PrintAircrafts (aircrafts):
    for aircraft in aircrafts:
        PrintAircraft(aircraft)
        print("-" * 20)

def AddAircrafts (aircrafts, aircraft):
    aircrafts.append(aircraft)

def RemoveAircrafts (aircrafts, callsign):
    for aircraft in aircrafts:
        if aircraft.callsign == callsign:
            aircrafts.remove(aircraft)
            return 0
    return -1

# LoadAircraftPositions extrae de un archivo en qué aeropuerto está cada avión y lo guarda en un diccionario.
def LoadAircraftPositions(filename):
    positions = {}
    try:
        with open(filename, "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 3:
                    callsign = parts[0]
                    airport = parts[2]
                    positions[callsign] = airport
    except FileNotFoundError:
        return {}
    return positions

# LoadAircraftsWithPositions combina la lista de aviones con ese diccionario para rellenar o actualizar la ubicación de cada aeronave.
def LoadAircraftsWithPositions(aircrafts_file, positions_file):
    aircrafts = LoadAircrafts(aircrafts_file)
    positions = LoadAircraftPositions(positions_file)
    for aircraft in aircrafts:
        if aircraft.callsign in positions:
            aircraft.location = positions[aircraft.callsign]
    return aircrafts

# Test section
if __name__ == "__main__":
    folder = "OY"
    ac_file = os.path.join(folder, "Aircrafts.txt")
    pos_a_file = os.path.join(folder, "AircraftInitialPositions_A.txt")

    fleet_a = LoadAircraftsWithPositions(ac_file, pos_a_file)
    print(f"Flota cargada desde {folder} (Posiciones A):")
    PrintAircrafts(fleet_a)
