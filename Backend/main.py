import json
import sys
from pathlib import Path
from threading import RLock
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
from Backend.live_loop import LiveBuildingLoop
DATA_DIR = BASE_DIR / ("Data" if (BASE_DIR / "Data").exists() else "data")
CONTROL_FILE = DATA_DIR / "control_results.csv"
VERIFICATION_FILE = DATA_DIR / "verification_results.csv"
ANOMALY_FILE = DATA_DIR / "anomaly_detection_results.csv"
PREDICTION_FILE = DATA_DIR / "energy_prediction_results.csv"
live_building_loop = LiveBuildingLoop()
_lock = RLock()
_snapshot = None

def snapshot(advance=False):
    global _snapshot
    with _lock:
        if advance or _snapshot is None:
            _snapshot = live_building_loop.step()
        return _snapshot

# =========================================================
# FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title="SmartBuild AI API"
)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def load_csv(path: Path) -> pd.DataFrame:

    if not path.exists():

        raise HTTPException(
            status_code=404,
            detail={
                "error": "Required data file not found",
                "file": str(path),
            },
        )

    try:

        return pd.read_csv(path)

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail={
                "error": "Could not read data file",
                "file": str(path),
                "reason": str(exc),
            },
        )


def to_records(df: pd.DataFrame) -> list:
    """
    DataFrame -> JSON-safe list of dictionaries.
    NaN becomes null.
    """

    return json.loads(
        df.to_json(
            orient="records",
            date_format="iso",
        )
    )


def latest_rows(df: pd.DataFrame) -> pd.DataFrame:

    latest = df["timestamp"].max()

    return df[
        df["timestamp"] == latest
    ]


def r(value, digits=2):

    return round(
        float(value),
        digits,
    )


# =========================================================
# BASIC API
# =========================================================

@app.get("/")
def root():

    return {
        "system": "SmartBuild AI",
        "status": "running",
        "message": "Smart Building Energy Management API",
    }


# =========================================================
# HEALTH CHECK
# =========================================================

@app.get("/health")
def health():

    files = {
        f.name: f.exists()
        for f in [
            CONTROL_FILE,
            VERIFICATION_FILE,
            ANOMALY_FILE,
            PREDICTION_FILE,
        ]
    }

    return {
        "status": "healthy",
        "data_dir": str(DATA_DIR),
        "data_files_found": files,
        "all_files_present": all(
            files.values()
        ),
    }


# =========================================================
# BUILDING SUMMARY
# =========================================================

@app.get("/building/summary")
def building_summary():

    df = load_csv(
        CONTROL_FILE
    )

    building_power = (
        df.groupby("timestamp")[
            "total_power_kw"
        ].sum()
    )

    return {

        "number_of_rooms":
            int(
                df["room_id"].nunique()
            ),

        "total_records":
            int(
                len(df)
            ),

        "average_occupancy":
            r(
                df["occupancy"].mean()
            ),

        "average_temperature":
            r(
                df["temperature_c"].mean()
            ),

        "average_co2":
            r(
                df["co2_ppm"].mean()
            ),

        "average_power_kw":
            r(
                building_power.mean()
            ),
    }


# =========================================================
# CURRENT BUILDING STATUS
# =========================================================

@app.get("/building/status")
def building_status():

    df = load_csv(
        CONTROL_FILE
    )

    now = latest_rows(df)

    return {

        "timestamp":
            str(
                now["timestamp"].iloc[0]
            ),

        "occupancy":
            int(
                now["occupancy"].sum()
            ),

        "temperature_c":
            r(
                now["temperature_c"].mean()
            ),

        "co2_ppm":
            r(
                now["co2_ppm"].mean()
            ),

        "current_power_kw":
            r(
                now["total_power_kw"].sum()
            ),

        "optimized_power_kw":
            r(
                now[
                    "optimized_total_power_kw"
                ].sum()
            ),
    }


# =========================================================
# ANOMALIES
# =========================================================

@app.get("/anomalies")
def anomalies():

    df = load_csv(
        ANOMALY_FILE
    )

    bad = (
        df[
            df["status"] == "Anomaly"
        ]
        .sort_values(
            "timestamp",
            ascending=False,
        )
    )

    cols = [

        "timestamp",
        "room_id",
        "occupancy",
        "temperature_c",
        "co2_ppm",
        "hvac_kw",
        "equipment_kw",
        "total_power_kw",
        "anomaly_score",

    ]

    cols = [
        c
        for c in cols
        if c in bad.columns
    ]

    return {

        "total_anomalies":
            int(
                len(bad)
            ),

        "total_records":
            int(
                len(df)
            ),

        "recent_anomalies":
            to_records(
                bad[
                    cols
                ].head(10)
            ),
    }


# =========================================================
# ENERGY PREDICTION
# =========================================================

@app.get("/energy/prediction")
def energy_prediction():

    df = load_csv(
        PREDICTION_FILE
    ).tail(50)

    cols = [

        "timestamp",
        "total_power_kw",
        "future_power_kw",
        "predicted_power_kw",

    ]

    return {

        "count":
            int(
                len(df)
            ),

        "records":
            to_records(
                df[cols]
            ),
    }


# =========================================================
# OPTIMIZATION
# =========================================================

@app.get("/optimization")
def optimization():

    df = load_csv(
        CONTROL_FILE
    )

    baseline = df.groupby("timestamp")["total_power_kw"].sum().mean()

    optimized = df.groupby("timestamp")["optimized_total_power_kw"].sum().mean()

    saved = (
        baseline - optimized
    )

    return {

        "power_basis": "Mean building power across historical intervals",
        "baseline_energy_kwh": r(df["total_power_kw"].sum() * 0.25),
        "optimized_energy_kwh": r(df["optimized_total_power_kw"].sum() * 0.25),
        "energy_saved_kwh": r((df["total_power_kw"].sum() - df["optimized_total_power_kw"].sum()) * 0.25),
        "baseline_power_kw":
            r(
                baseline
            ),

        "optimized_power_kw":
            r(
                optimized
            ),

        "power_saved_kw":
            r(
                saved
            ),

        "saving_percentage":
            r(
                saved / baseline * 100
            )
            if baseline
            else 0,
    }


# =========================================================
# VERIFICATION
# =========================================================

@app.get("/verification")
def verification():

    df = load_csv(
        VERIFICATION_FILE
    )

    return {

        "post_control_verified": False,
        "compliance_basis": "Baseline sensor readings",
        "temperature_compliance":
            r(
                df[
                    "temperature_ok"
                ].mean()
                * 100
            ),

        "co2_compliance":
            r(
                df[
                    "co2_ok"
                ].mean()
                * 100
            ),

        "overall_compliance":
            r(
                df[
                    "comfort_iaq_ok"
                ].mean()
                * 100
            ),
    }


# =========================================================
# ROOM MONITORING
# =========================================================

@app.get("/rooms")
def rooms():

    df = load_csv(
        CONTROL_FILE
    )

    now = (
        latest_rows(df)
        .sort_values("room_id")
    )

    out = pd.DataFrame({

        "room_id":
            now["room_id"],

        "floor":
            now["floor"],

        "room_type":
            now["room_type"],

        "occupancy":
            now["occupancy"],

        "temperature_c":
            now["temperature_c"],

        "co2_ppm":
            now["co2_ppm"],
        "humidity_percent": now["humidity_percent"],

        "power_kw":
            now["total_power_kw"],

        "optimized_power_kw":
            now[
                "optimized_total_power_kw"
            ],

        "control_mode":
            now["control_mode"],

        "control_message":
            now["control_message"],
    })

    return {

        "timestamp":
            str(
                now[
                    "timestamp"
                ].iloc[0]
            ),

        "rooms":
            to_records(out),
    }



@app.get("/simulation/step")
def simulation_step():
    result = snapshot(True)
    return {k: result[k] for k in ("status", "timestamp", "summary", "rooms")}

@app.get("/building/live-status")
def live_building_status():
    return {"status": "success", "data": snapshot()["summary"]}

@app.get("/ml/live-loop")
def ml_live_loop():
    return snapshot(True)

@app.get("/ml/live-input")
def ml_live_input():
    result = snapshot()
    return {"status": "success", "timestamp": result["timestamp"], "features": result["prediction"]["features"]}

def section(name):
    result = snapshot()
    return {"status": "success", "timestamp": result["timestamp"], **result[name]}

@app.get("/ml/live-prediction")
def ml_live_prediction():
    return section("prediction")

@app.get("/ml/live-anomalies")
def ml_live_anomalies():
    return section("anomalies")

@app.get("/ml/live-optimization")
def ml_live_optimization():
    return section("optimization")

@app.get("/ml/live-control")
def ml_live_control():
    return section("control")

@app.get("/ml/live-verification")
def ml_live_verification():
    return section("verification")

@app.get("/ml/live-metrics")
def ml_live_metrics():
    result = snapshot()
    return {"status": "success", "timestamp": result["timestamp"], "metrics": result["metrics"]}
