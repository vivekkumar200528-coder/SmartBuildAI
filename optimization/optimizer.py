import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model.live_optimizer import LiveOptimizer


INPUT_FILE = "data/virtual_building_data.csv"

OUTPUT_FILE = "data/optimization_results.csv"


# ==========================================================
# COMFORT / IAQ LIMITS
# ==========================================================

MIN_COMFORT_TEMP = 22.0
MAX_COMFORT_TEMP = 26.0

MAX_CO2 = 1000


# ==========================================================
# OPTIMIZATION FUNCTION
# ==========================================================

def optimize_room(row, high_demand):

    result = LiveOptimizer().optimize_room(dict(row))
    return (result["optimized_hvac_kw"], result["optimized_lighting_kw"],
            result["control_mode"], "; ".join(result["actions"]))


# ==========================================================
# MAIN
# ==========================================================

def main():

    print("Loading building data...")

    df = pd.read_csv(INPUT_FILE)

    print(
        f"Records loaded: {len(df)}"
    )


    # ======================================================
    # BUILDING POWER
    # ======================================================

    building_power = (
        df.groupby("timestamp")["total_power_kw"]
        .sum()
    )


    # ======================================================
    # DEFINE HIGH DEMAND
    # ======================================================

    demand_threshold = building_power.quantile(
        0.80
    )


    print(
        f"High-demand threshold: "
        f"{demand_threshold:.2f} kW"
    )


    # ======================================================
    # OPTIMIZE EACH ROOM
    # ======================================================

    optimized_hvac = []

    optimized_lighting = []

    actions = []

    reasons = []


    for index, row in df.iterrows():

        current_building_power = (
            building_power[row["timestamp"]]
        )

        high_demand = (
            current_building_power
            >= demand_threshold
        )


        hvac, lighting, action, reason = (
            optimize_room(
                row,
                high_demand
            )
        )


        optimized_hvac.append(hvac)

        optimized_lighting.append(lighting)

        actions.append(action)

        reasons.append(reason)


    # ======================================================
    # ADD RESULTS
    # ======================================================

    df["optimized_hvac_kw"] = optimized_hvac

    df["optimized_lighting_kw"] = optimized_lighting

    df["optimization_action"] = actions

    df["optimization_reason"] = reasons


    # ======================================================
    # CALCULATE OPTIMIZED POWER
    # ======================================================

    df["optimized_total_power_kw"] = (
        df["optimized_hvac_kw"]
        + df["optimized_lighting_kw"]
        + df["equipment_kw"]
    )


    # ======================================================
    # ENERGY SAVINGS
    # ======================================================

    df["power_saving_kw"] = (
        df["total_power_kw"]
        - df["optimized_total_power_kw"]
    )


    # ======================================================
    # SAVE RESULTS
    # ======================================================

    df.to_csv(
        OUTPUT_FILE,
        index=False
    )


    # ======================================================
    # SUMMARY
    # ======================================================

    original_power = (
        df["total_power_kw"].sum()
    )

    optimized_power = (
        df["optimized_total_power_kw"].sum()
    )

    savings = (
        original_power
        - optimized_power
    )

    savings_percentage = (
        savings / original_power
    ) * 100


    print("\nOPTIMIZATION RESULTS")
    print("--------------------")

    print(
        f"Baseline energy: "
        f"{original_power * .25:.2f} kWh"
    )

    print(
        f"Estimated optimized energy: "
        f"{optimized_power * .25:.2f} kWh"
    )

    print(
        f"Estimated energy reduction: "
        f"{savings * .25:.2f} kWh"
    )

    print(
        f"Reduction percentage: "
        f"{savings_percentage:.2f}%"
    )


    print("\nACTIONS")

    print(
        df["optimization_action"]
        .value_counts()
    )


    print(
        f"\nResults saved to: "
        f"{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()