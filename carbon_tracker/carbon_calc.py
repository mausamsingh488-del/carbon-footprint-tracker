"""
Simple, transparent emission-factor based carbon calculations.
Factors are approximate global averages (kg CO2e per unit) intended for an
educational tracker — not for scientific or regulatory reporting.
"""

# kg CO2e per unit, used by both the quick calculator and the activity tracker
EMISSION_FACTORS = {
    "electricity_kwh": 0.475,   # kg CO2e per kWh (grid average)
    "car_km": 0.192,            # kg CO2e per km (average petrol car)
    "bike_km": 0.041,           # kg CO2e per km (bus/rail average; cycling ~0)
    "flight_hour": 90.0,        # kg CO2e per hour of flight (short/medium haul avg)
    "waste_kg": 0.58,           # kg CO2e per kg of general household waste
    "water_l": 0.0003,          # kg CO2e per litre of treated water
}

DIET_MONTHLY_KG = {
    "vegan": 60.0,
    "vegetarian": 95.0,
    "mixed": 150.0,
    "heavy_meat": 230.0,
}

# Rough per-unit factors used by the free-form Activity Tracker, keyed by category
CATEGORY_DEFAULT_FACTOR = {
    "electricity": 0.475,   # per kWh
    "transport": 0.192,     # per km (assume driving unless user notes otherwise)
    "diet": 3.0,             # per meal (rough average)
    "waste": 0.58,          # per kg
    "water": 0.0003,        # per litre
    "other": 1.0,           # generic fallback per unit
}


def calculate_quick_footprint(electricity_kwh, car_km, bike_km, flights_hours, diet_type, waste_kg):
    """Returns a dict breakdown (kg CO2e) and a monthly total."""
    electricity = electricity_kwh * EMISSION_FACTORS["electricity_kwh"]
    transport = car_km * EMISSION_FACTORS["car_km"] + bike_km * EMISSION_FACTORS["bike_km"]
    flights = flights_hours * EMISSION_FACTORS["flight_hour"]
    diet = DIET_MONTHLY_KG.get(diet_type, DIET_MONTHLY_KG["mixed"])
    waste = waste_kg * EMISSION_FACTORS["waste_kg"]

    breakdown = {
        "Electricity": round(electricity, 2),
        "Transport": round(transport, 2),
        "Flights": round(flights, 2),
        "Diet": round(diet, 2),
        "Waste": round(waste, 2),
    }
    total = round(sum(breakdown.values()), 2)
    return breakdown, total


def estimate_activity_carbon(category, quantity):
    factor = CATEGORY_DEFAULT_FACTOR.get(category, 1.0)
    return round(quantity * factor, 3)


def get_recommendations(breakdown):
    """Return a short list of tips, biased toward whichever category is largest."""
    tips = {
        "Electricity": [
            "Switch to LED bulbs to cut lighting energy use by up to 80%.",
            "Unplug idle electronics — phantom load can be 5-10% of a home's bill.",
            "Consider a renewable energy plan or rooftop solar if available in your area.",
        ],
        "Transport": [
            "Try carpooling or public transport twice a week to cut commute emissions.",
            "Combine errands into a single trip to reduce total driving distance.",
            "Consider a bike or e-bike for trips under 5 km.",
        ],
        "Flights": [
            "Choose direct flights — takeoff and landing burn the most fuel.",
            "Offset unavoidable flights through a certified carbon offset program.",
            "Consider video calls instead of short business trips when possible.",
        ],
        "Diet": [
            "Try one or two plant-based days per week — meat has the highest food footprint.",
            "Buy local and seasonal produce to cut transport emissions.",
            "Reduce food waste by planning meals and portions.",
        ],
        "Waste": [
            "Start composting food scraps to divert waste from landfills.",
            "Recycle paper, glass, and plastics consistently.",
            "Choose products with minimal or recyclable packaging.",
        ],
    }
    if not breakdown:
        return tips["Electricity"][:2] + tips["Transport"][:1]
    top_category = max(breakdown, key=breakdown.get)
    general = [
        "Track your activities weekly — awareness alone typically reduces footprint by 5-10%.",
    ]
    return tips.get(top_category, []) + general
