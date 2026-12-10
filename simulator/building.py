BUILDING = {"name": "SmartBuild Academic", "building_type": "Academic", "floors": 6, "rooms_per_floor": 13, "area_per_room_m2": 100}
ROOM_TYPES = {
    "office": {"max_occupancy": 8, "area_m2": 35},
    "meeting": {"max_occupancy": 12, "area_m2": 45},
    "classroom": {"max_occupancy": 60, "area_m2": 90},
    "lab": {"max_occupancy": 30, "area_m2": 120},
    "library": {"max_occupancy": 80, "area_m2": 240},
    "conference": {"max_occupancy": 40, "area_m2": 100},
}
# Ground through fifth floor; IDs remain one-based for API compatibility.
FLOOR_PLAN = [(4,0,3,0,1),(8,2,2,0,0),(6,4,2,0,0),(6,4,2,0,1),(6,2,2,1,0),(4,2,2,1,1)]
INFRASTRUCTURE = {"washrooms_per_floor": 2, "corridors_per_floor": 1, "shared_lifts": 2, "stairs_per_floor": 2, "parking_areas": 1}

def create_rooms():
    rooms = []
    for floor, counts in enumerate(FLOOR_PLAN, 1):
        types = [kind for kind, count in zip(("classroom", "lab", "office", "library", "conference"), counts) for _ in range(count)]
        for n, kind in enumerate(types, 1):
            rooms.append({"room_id": f"F{floor}-R{n}", "floor": floor, "room_number": n, "room_type": kind, **ROOM_TYPES[kind]})
    return rooms

if __name__ == "__main__":
    print(BUILDING, len(create_rooms()))
