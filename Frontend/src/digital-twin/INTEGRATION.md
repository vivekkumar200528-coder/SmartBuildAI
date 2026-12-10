# SmartBuild AI Digital Twin — integration

This is an additive frontend feature. It consumes the existing FastAPI `GET /rooms` endpoint. No changes to `Backend/main.py` are required.

## 1. Install dependencies

Run from the project root:

```powershell
cd Frontend
npm install three @react-three/fiber @react-three/drei
cd ..
```

## 2. Copy files

Copy `DigitalTwin.jsx` and `digital-twin.css` into `Frontend/src/digital-twin/`.

## 3. Integrate into your existing dashboard

In `Frontend/src/App.jsx`, add:

```jsx
import DigitalTwin from "./digital-twin/DigitalTwin";
```

Inside the dashboard JSX, place:

```jsx
<DigitalTwin />
```

Recommended location: after the building KPI cards and before the detailed room monitoring section. Do not replace `App.jsx`; this package is additive so your existing charts and modules remain intact.

## 4. API configuration (optional)

Default API URL is `http://127.0.0.1:8000`. To change it, create `Frontend/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Restart Vite after editing `.env`.

## 5. Run

From project root:

```powershell
npm run dev
```

Verify `http://127.0.0.1:8000/rooms` returns JSON with `timestamp` and `rooms`. The saved backend's `/rooms` response includes `room_id`, `floor`, `room_type`, `occupancy`, `temperature_c`, `co2_ppm`, `power_kw`, `optimized_power_kw`, and `control_mode`. Humidity is optional and displays a zero fallback if omitted.

## Included

- Architectural cutaway representation of 3 stacked floors and 5 rooms per floor.
- All-floor and individual-floor views.
- Selectable rooms with occupancy, temperature, humidity, CO2, current/optimized power and control mode.
- Room state colors: normal, unoccupied, attention.
- Drag-to-orbit, scroll-to-zoom.
- 10-second polling of existing room telemetry.

## Accuracy note

This is an architectural visualization of the virtual building, not a BIM-accurate construction model. Room dimensions and furniture are illustrative. Values are simulator-generated; the feature does not send commands to physical HVAC, lighting, or BMS equipment.
