import pandas as pd
from live_controller import LiveController


INPUT_FILE = "data/optimization_results.csv"

OUTPUT_FILE = "data/control_results.csv"


# ==========================================================
# CONTROL FUNCTION
# ==========================================================

def determine_control(row):

    result = LiveController().control_room(dict(row), dict(row))
    def percent(target, baseline):
        return round(100 * target / baseline, 2) if baseline > 0 else 0
    return (percent(result["optimized_hvac_kw"], row["hvac_kw"]),
            percent(result["optimized_lighting_kw"], row["lighting_kw"]),
            result["control_mode"], "; ".join(result["commands"]))


# ==========================================================
# MAIN
# ==========================================================

def main():

    print("Loading optimization results...")

    df = pd.read_csv(INPUT_FILE)

    print(
        f"Records loaded: {len(df)}"
    )


    # ======================================================
    # GENERATE CONTROL COMMANDS
    # ======================================================

    hvac_commands = []

    lighting_commands = []

    modes = []

    messages = []


    for _, row in df.iterrows():

        (
            hvac,
            lighting,
            mode,
            message
        ) = determine_control(row)


        hvac_commands.append(hvac)

        lighting_commands.append(lighting)

        modes.append(mode)

        messages.append(message)


    # ======================================================
    # ADD CONTROL RESULTS
    # ======================================================

    df["hvac_command_percent"] = hvac_commands

    df["lighting_command_percent"] = lighting_commands

    df["control_mode"] = modes

    df["control_message"] = messages


    # ======================================================
    # SAVE RESULTS
    # ======================================================

    df["optimized_hvac_kw"] = (df["hvac_kw"] * df["hvac_command_percent"] / 100).round(2)
    df["optimized_lighting_kw"] = (df["lighting_kw"] * df["lighting_command_percent"] / 100).round(2)
    df["optimized_total_power_kw"] = df["optimized_hvac_kw"] + df["optimized_lighting_kw"] + df["equipment_kw"]
    df["power_saving_kw"] = df["total_power_kw"] - df["optimized_total_power_kw"]
    df.to_csv(
        OUTPUT_FILE,
        index=False
    )


    # ======================================================
    # DISPLAY SUMMARY
    # ======================================================

    print("\nCONTROL SUMMARY")
    print("---------------")

    print(
        df["control_mode"]
        .value_counts()
    )


    print(
        f"\nResults saved to: "
        f"{OUTPUT_FILE}"
    )


    # ======================================================
    # SHOW EXAMPLES
    # ======================================================

    print("\nSAMPLE CONTROL ACTIONS")
    print("----------------------")

    print(
        df[
            [
                "timestamp",
                "room_id",
                "occupancy",
                "temperature_c",
                "co2_ppm",
                "hvac_command_percent",
                "lighting_command_percent",
                "control_mode",
                "control_message"
            ]
        ].head(10)
    )


if __name__ == "__main__":
    main()