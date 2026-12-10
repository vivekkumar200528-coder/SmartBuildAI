import React, { useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Html, Environment } from "@react-three/drei";
import * as THREE from "three";
import "./digital-twin.css";

const EMPTY = [];
const roomTypes = ["office", "office", "meeting", "lab", "office"];
const num = (v, d=0) => Number.isFinite(Number(v)) ? Number(v) : d;

function normalize(raw) {
  const id = raw.room_id || raw.id || `F${raw.floor || 1}-R1`;
  const match = String(id).match(/F(\d+)-R(\d+)/i);
  const floor = num(raw.floor, match ? +match[1] : 1);
  const n = match ? +match[2] : num(raw.room_number, 1);
  return {
    ...raw, room_id:id, floor, room_type:String(raw.room_type || roomTypes[n-1] || "office").toLowerCase(),
    occupancy:num(raw.occupancy), temperature_c:num(raw.temperature_c), humidity_percent:num(raw.humidity_percent),
    co2_ppm:num(raw.co2_ppm), power_kw:num(raw.total_power_kw ?? raw.current_power_kw ?? raw.power_kw),
    optimized_power_kw:num(raw.optimized_power_kw ?? raw.optimized_total_power_kw, NaN),
    control_mode:raw.control_mode || "Monitoring"
  };
}
const status = r => r.co2_ppm > 1000 || r.temperature_c > 26 || (r.temperature_c > 0 && r.temperature_c < 22)
  ? "attention" : r.occupancy <= 0 ? "unoccupied" : "normal";

const PLAN=[[4,0,3,0,1],[8,2,2,0,0],[6,4,2,0,0],[6,4,2,0,1],[6,2,2,1,0],[4,2,2,1,1]];
const TYPES=['classroom','lab','office','library','conference'];
const layout=PLAN.flatMap((counts,i)=>counts.flatMap((n,j)=>Array(n).fill(TYPES[j])).map((type,j)=>({room_id:`F${i+1}-R${j+1}`,floor:i+1,room_type:type})));
const metrics={Occupancy:['occupancy',0,80,'people'],Temperature:['temperature_c',20,30,'°C'],Humidity:['humidity_percent',30,80,'%'],CO2:['co2_ppm',400,1400,'ppm'],Power:['power_kw',0,12,'kW']};
function Block({p,s,c,opacity=1}){return <mesh position={p}><boxGeometry args={s}/><meshStandardMaterial color={c} roughness={.75} transparent={opacity<1} opacity={opacity}/></mesh>}
function Desk({x,z,c='#a88b68'}){return <group position={[x,0,z]}><Block p={[0,.65,0]} s={[1,.09,.55]} c={c}/><Block p={[0,.32,0]} s={[.75,.64,.4]} c="#69757b"/><Block p={[0,.3,.65]} s={[.4,.1,.4]} c="#45677a"/><Block p={[0,.55,.84]} s={[.4,.5,.08]} c="#45677a"/></group>}
function Room({room,position,selected,onSelect,mode,metric,side,detail}){
 const state=room.missing?'missing':status(room); const [key,lo,hi]=metrics[metric];
 const color=room.missing?'#b6bec4':mode==='Heatmap'?new THREE.Color().setHSL(.66*(1-THREE.MathUtils.clamp((room[key]-lo)/(hi-lo),0,1)),.75,.48):selected?'#e8c36a':'#d8d1c3';
 return <group position={position} onClick={e=>{e.stopPropagation();onSelect(room)}}>
 <Block p={[0,.07,0]} s={[3.8,.14,4.8]} c={color}/>
 <Block p={[-1.9,.85,0]} s={[.09,1.6,4.8]} c="#eeeae1"/>
 <Block p={[1.9,.85,0]} s={[.09,1.6,4.8]} c="#eeeae1"/>
 <Block p={[0,.45,side*2.35]} s={[3.8,.7,.12]} c="#e5e1d8"/>
 <Block p={[0,1.3,side*2.35]} s={[3.3,.95,.08]} c="#91b9cf" opacity={.65}/>
 <Block p={[-1.25,.85,-side*2.35]} s={[1.25,1.6,.1]} c="#eeeae1"/>
 <Block p={[1.25,.85,-side*2.35]} s={[1.25,1.6,.1]} c="#eeeae1"/>
 {room.room_type==='library'?[-1.15,0,1.15].map(x=><group key={x}><Block p={[x,.8,0]} s={[.45,1.5,2.8]} c="#8a6548"/>{detail&&[.35,.8,1.25].map(y=><Block key={y} p={[x,y,0]} s={[.49,.24,2.6]} c="#597b8b"/>)}</group>):room.room_type==='conference'?<><Block p={[0,.65,0]} s={[1.5,.15,2.8]} c="#9c7956"/>{[-1,1].map(x=>[-.9,0,.9].map(z=><Block key={`${x}-${z}`} p={[x,.35,z]} s={[.45,.6,.45]} c="#45677a"/>))}</>:<>{(room.room_type==='office'?[[0,0]]:[[-.85,-1],[.85,-1],[-.85,.5],[.85,.5]]).map(([x,z],i)=><Desk key={i} x={x} z={z} c={room.room_type==='lab'?'#b7c9cb':'#a88b68'}/>)}<Block p={[0,1.15,side*2.2]} s={[2.3,.65,.06]} c="#fafafa"/></>}
 <Block p={[1.5,.18,-side*1.9]} s={[.3,.12,.3]} c={state==='attention'?'#e06b4f':state==='normal'?'#4b9b78':'#9aa7b5'}/>
 {selected&&<Block p={[0,.16,0]} s={[3.8,.04,4.8]} c="#e8b54d" opacity={.35}/>}
 {(detail||selected)&&<Html position={[0,2,0]} center distanceFactor={18} style={{pointerEvents:'none'}}><div className="twin-room-label"><b>{room.room_id}</b><span>{room.missing?'No data':mode==='Heatmap'?`${room[key]} ${metrics[metric][3]}`:room.room_type}</span></div></Html>}
 </group>
}
function Floor({floor,rooms,selectedRoom,onSelect,mode,metric,detail}){
 const y=(floor-1)*(mode==='Exploded'?5.5:3.1); const exterior=mode==='Exterior';
 return <group position={[0,y,0]}>
 <Block p={[0,-.12,0]} s={[32,.24,13]} c="#c8c9c5"/>
 <Block p={[0,.02,0]} s={[31.8,.05,2.8]} c="#aebbc0"/>
 {rooms.map((r,i)=>{const side=i<7?-1:1;return exterior?null:<Room key={r.room_id} room={r} position={[-11.5+(i%7)*3.85,0,side*3.85]} side={side} selected={selectedRoom?.room_id===r.room_id} onSelect={onSelect} mode={mode} metric={metric} detail={detail}/>})}
 {[-1,1].map(side=><group key={side}>
 <Block p={[side*14.8,.8,3.8]} s={[2,1.6,4.8]} c="#d5e1e2"/>
 {!exterior&&<><Html position={[side*14.8,1.9,3.8]} center distanceFactor={18}><div className="twin-floor-tag">WC</div></Html>{Array.from({length:10},(_,i)=><Block key={i} p={[side*14.8,.12+i*.14,-5.8+i*.42]} s={[1.8,.24,.44]} c="#8e9da5"/>)}</>}
 {exterior&&<><Block p={[0,.4,side*6.45]} s={[32,.8,.22]} c="#e5e1d8"/><Block p={[0,2.65,side*6.45]} s={[32,.65,.25]} c="#e5e1d8"/>{Array.from({length:14},(_,i)=><group key={i}><Block p={[-14.8+i*2.28,1.5,side*6.45]} s={[2.05,1.55,.12]} c="#507e98" opacity={.85}/><Block p={[-15.9+i*2.28,1.5,side*6.5]} s={[.16,2.8,.3]} c="#e9e4da"/></group>)}</>}
 <Block p={[side*15.95,1.5,0]} s={[.2,exterior?3:1.4,13]} c="#c5c2b9"/>
 </group>)}
 {[-1,1].map(s=><Block key={s} p={[s*.85,1.3,-.1]} s={[1.45,2.6,.9]} c="#788e9b"/>)}
 {!exterior&&<Html position={[-16.8,.3,0]} center distanceFactor={20}><div className="twin-floor-tag">{floor===1?'GROUND':`FLOOR ${floor-1}`}</div></Html>}
 </group>
}
function Building({rooms,floor,selectedRoom,onSelect,mode,metric}){
 const exterior=mode==='Exterior'; const floors=[1,2,3,4,5,6].filter(f=>floor==='all'||+floor===f);
 return <group>
 <Block p={[0,-.4,4]} s={[43,.3,30]} c="#a7b7a2"/>
 <Block p={[0,-.21,12]} s={[36,.08,8]} c="#727d83"/>
 {Array.from({length:10},(_,i)=><group key={i}><Block p={[-16+i*3.5,-.15,12]} s={[.08,.025,5]} c="#f5f4e8"/>{i%3!==2&&<><Block p={[-14.4+i*3.5,.22,12]} s={[1.65,.65,3.4]} c={['#526b80','#d9d9d5','#a36554'][i%3]}/><Block p={[-14.4+i*3.5,.65,12]} s={[1.35,.35,1.7]} c="#344e60"/></>}</group>)}
 {[-19,19].map(x=>[-5,2,9,16].map(z=><group key={`${x}-${z}`} position={[x,0,z]}><mesh position={[0,.8,0]}><cylinderGeometry args={[.12,.18,1.6,8]}/><meshStandardMaterial color="#84694e"/></mesh><mesh position={[0,2,0]}><sphereGeometry args={[.9,10,8]}/><meshStandardMaterial color="#557d50"/></mesh></group>))}
 {floors.map(f=><Floor key={f} floor={f} rooms={rooms.filter(r=>r.floor===f)} selectedRoom={selectedRoom} onSelect={onSelect} mode={mode} metric={metric} detail={floor!=='all'}/>)}
 {exterior&&floor==='all'&&<><Block p={[0,18.6,0]} s={[32.5,.35,13.5]} c="#d4d5d0"/><Block p={[0,1.5,6.65]} s={[4,3,.25]} c="#284f65"/><Block p={[0,3,7.6]} s={[6,.25,2.4]} c="#c4c8c7"/>{Array.from({length:12},(_,i)=><group key={i} position={[-12+(i%6)*4.5,19.1,-3+Math.floor(i/6)*4]} rotation={[-.15,0,0]}><Block p={[0,0,0]} s={[3.7,.12,2.4]} c="#244e76"/></group>)}</>}
 </group>
}
function Metric({label,value,unit}) { return <div className="twin-metric"><span>{label}</span><strong>{value}<small>{unit}</small></strong></div>; }

export default function DigitalTwin({ rooms: liveRooms = EMPTY, timestamp, optimizationRooms = EMPTY }) {
  const [floor,setFloor]=useState("all");
  const [mode,setMode]=useState("Exterior");
  const [metric,setMetric]=useState("Temperature");
  const [selectedId,setSelectedId]=useState(null);
  const rooms=useMemo(()=>{
    const optimized=new Map(optimizationRooms.map(r=>[r.room_id,r]));
    return liveRooms.map(raw=>{
      const opt=optimized.get(raw.room_id);
      return normalize({...raw, optimized_power_kw:opt?.optimized_power_kw ?? raw.optimized_power_kw, control_mode:opt?.control_mode ?? raw.control_mode});
    });
  },[liveRooms,optimizationRooms]);
  const modelRooms=layout.map(r=>rooms.find(l=>l.room_id===r.room_id)||{...r,missing:true});
  const selected=rooms.find(r=>r.room_id===selectedId) || null;
  const setSelected=room=>setSelectedId(room?.room_id ?? null);
  const loading=rooms.length===0;
  const updated=timestamp || rooms[0]?.timestamp;
  const shown=rooms.filter(r=>floor==="all" || r.floor===+floor);
  const occupancy=shown.reduce((s,r)=>s+r.occupancy,0);
  const power=shown.reduce((s,r)=>s+r.power_kw,0);
  const temp=shown.length ? shown.reduce((s,r)=>s+r.temperature_c,0)/shown.length : 0;
  const alerts=shown.filter(r=>status(r)==="attention").length;
  return <section className="digital-twin">
    <header className="twin-heading"><div><div className="twin-eyebrow">SPATIAL MONITORING / DIGITAL TWIN</div><h2>Building digital twin</h2><p>Architectural room model connected to virtual sensor telemetry</p></div><div className="twin-live"><i/> SIMULATED LIVE DATA</div></header>
    <div className="twin-toolbar"><div className="twin-floor-tabs">{["all","1","2","3","4","5","6"].map(f=><button key={f} className={floor===f?"active":""} onClick={()=>setFloor(f)}>{f==="all"?"All floors":(+f===1?"Ground":`Floor ${+f-1}`)}</button>)}</div><span className="twin-updated">{updated?`Updated ${new Date(updated).toLocaleTimeString()}`:"Waiting for telemetry"}</span></div>
    <div className="twin-toolbar"><div className="twin-floor-tabs">{["Exterior","Cutaway","Exploded","Heatmap"].map(m=><button key={m} className={mode===m?"active":""} onClick={()=>{setMode(m);if(m==="Exterior")setFloor("all");}}>{m}</button>)}</div>{mode==="Heatmap"&&<select value={metric} onChange={e=>setMetric(e.target.value)}>{Object.keys(metrics).map(m=><option key={m}>{m}</option>)}</select>}</div>
    <div className="twin-layout">
      <div className="twin-viewport">
        {loading&&<div className="twin-overlay">Loading room telemetry…</div>}
        <Canvas camera={{position:[45,38,55],fov:42}} shadows><color attach="background" args={["#edf1f3"]}/><ambientLight intensity={1.1}/><directionalLight position={[8,15,10]} intensity={2} castShadow/><Building rooms={modelRooms} mode={mode} metric={metric} floor={floor} selectedRoom={selected} onSelect={setSelected}/><OrbitControls makeDefault target={[0,mode==="Exploded"?14:8,0]} minDistance={5} maxDistance={110} maxPolarAngle={Math.PI/2.02}/></Canvas>
        <div className="twin-legend">{mode==="Heatmap"?<span>Blue: {metrics[metric][1]} · Red: {metrics[metric][2]} {metrics[metric][3]} · Grey: no data</span>:<><span><i className="normal"/>Normal</span><span><i className="empty"/>Unoccupied</span><span><i className="alert"/>Attention</span></>}</div>
      </div>
      <aside className="twin-sidepanel">
        <div className="twin-panel-title">Building snapshot</div>
        <div className="twin-metrics"><Metric label="Rooms shown" value={shown.length} unit="/ 66"/><Metric label="Occupancy" value={occupancy} unit=" people"/><Metric label="Average temperature" value={temp.toFixed(1)} unit="°C"/><Metric label="Current power" value={power.toFixed(2)} unit=" kW"/></div>
        <div className="twin-alert-strip"><b>{alerts}</b> rooms outside comfort / IAQ thresholds</div><div className="twin-panel-divider"/>
        <div className="twin-panel-title">Room inspector</div>
        {selected ? <div className="twin-room-detail">
          <div className="twin-room-detail-head"><div><strong>{selected.room_id}</strong><span>{selected.room_type}</span></div><button onClick={()=>setSelected(null)}>×</button></div>
          <div className="twin-detail-grid"><Metric label="Occupancy" value={selected.occupancy} unit=" people"/><Metric label="Temperature" value={selected.temperature_c.toFixed(1)} unit="°C"/><Metric label="Humidity" value={selected.humidity_percent.toFixed(1)} unit="%"/><Metric label="CO₂" value={Math.round(selected.co2_ppm)} unit=" ppm"/><Metric label="Power" value={selected.power_kw.toFixed(2)} unit=" kW"/><Metric label="Optimized power" value={Number.isFinite(selected.optimized_power_kw) ? selected.optimized_power_kw.toFixed(2) : "—"} unit=" kW"/></div>
          <div className="twin-control-mode">Operating mode <b>{selected.control_mode}</b></div><div className={`twin-status-pill ${status(selected)}`}>{status(selected)}</div>
        </div> : <div className="twin-empty-inspector">Select a room in the model to inspect sensor readings, energy use and operating status.</div>}
        <div className="twin-panel-foot">Drag to orbit · Scroll to zoom · Select a room to inspect</div>
      </aside>
    </div>
    <div className="twin-disclaimer">Prototype visualization. Values come from the SmartBuild AI virtual building simulator; no physical BMS equipment is being controlled.</div>
  </section>;
}
