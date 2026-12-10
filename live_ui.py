import json
from urllib.request import ProxyHandler, build_opener
import pandas as pd
import plotly.express as px
import streamlit as st
from rover_contract import CHANNELS


def get(route):
    client = build_opener(ProxyHandler({}))
    with client.open("http://127.0.0.1:8000/api/v1/" + route, timeout=3) as response:
        return json.load(response)


@st.fragment(run_every="2s")
def live_view(page):
    st.caption("LIVE ROVER · AS7341 · raw counts · receiver refresh every 2 seconds")
    try:
        state = get("rover/status")
        rows = pd.DataFrame(get("samples?limit=1000"))
    except (OSError, ValueError):
        st.error("Laptop receiver unavailable. Start the project with python run.py.")
        return
    if state["connected"]:
        st.success(f"ESP32 online · last poll {state['last_seen']} · {state['result']}")
    else:
        st.warning(f"Waiting for the ESP32 · {state['result']}. Join the rover Wi-Fi on this laptop.")
        if state["last_seen"]:
            st.caption(f"Last successful poll (UTC) {state['last_seen']}")
    d = state["telemetry"] or {}
    if page == "Overview":
        a,b,c = st.columns(3)
        a.metric("Saved samples in view",len(rows))
        b.metric("AS7341", "Detected" if d.get("spectral_connected") else ("Unavailable" if d else "—"))
        c.metric("GPS fix", "Acquired" if d.get("gps_fix") else ("Waiting" if d else "—"))
        st.caption("Showing up to the latest 1,000 saved spectra. Individual plants require operator identification.")
    if page in ("Overview","Crop Monitoring","Sensor Analytics"):
        if d:
            a,b,c = st.columns(3)
            a.metric("Spectrum age at poll",f"{d['spectral_age_ms']} ms" if d.get("spectral_age_ms") is not None else "—")
            b.metric("Firmware sample", d.get("sample_id"))
            c.metric("Movement", d.get("movement"))
        if d.get("gps_fix"):
            st.write("GPS at poll time", {"latitude":d.get("latitude"),"longitude":d.get("longitude"),"satellites":d.get("satellites"),"hdop":d.get("hdop")})
    if page == "AI Predictions":
        st.info("Live samples are unclassified until a validated AS7341 model and matching calibration are available.")
    if rows.empty:
        st.info("No accepted hardware samples yet. Keep the rover stationary while the AS7341 acquires a spectrum.")
        return
    if page in ("Overview", "Sensor Analytics"):
        latest = rows.iloc[0]
        st.subheader("Latest stored spectrum")
        st.caption(f"Sample {latest.sample_id} · received {latest.timestamp}")
        fig = px.line(x=[int(c) for c in CHANNELS[:8]], y=[latest[c] for c in CHANNELS[:8]],
                      markers=True, labels={"x":"Wavelength (nm)","y":"Raw counts"})
        st.plotly_chart(fig, use_container_width=True)
        st.write(f"Clear channel  **{latest['clear']}** counts     ·     Broad NIR  **{latest['nir']}** counts")
    if page == "Stress Map":
        points = rows.dropna(subset=["latitude","longitude"])
        st.caption(f"{len(points)} samples with capture-time GPS in the latest {len(rows)} records. Gray markers indicate unclassified spectra.")
        if points.empty:
            st.info("The original sketch supplies poll-time GPS. Use the included GPS-enabled sketch and acquire a stationary reading with an outdoor fix to place a sample.")
        else:
            layer = st.radio("Location display", ["Offline plot", "Street map"], horizontal=True)
            if layer == "Street map":
                st.map(points,latitude="latitude",longitude="longitude",color="#777777",size=35)
            else:
                chart = px.scatter(points, x="longitude", y="latitude", hover_data=["record_id","sample_id","status"],
                                   color_discrete_sequence=["#777777"], labels={"longitude":"Longitude (°)","latitude":"Latitude (°)"})
                st.plotly_chart(chart,use_container_width=True)
            st.dataframe(points[["record_id","latitude","longitude","status"]],hide_index=True)
            features = [dict(type="Feature",geometry=dict(type="Point",coordinates=[r.longitude,r.latitude]),
                             properties=dict(record_id=r.record_id,status=r.status,source="live_rover"))
                        for r in points.itertuples()]
            st.download_button("Export sampled locations", json.dumps(dict(type="FeatureCollection",features=features)),
                               "live-samples.geojson", "application/geo+json")
    else:
        st.dataframe(rows.head(8) if page=="Overview" else rows, use_container_width=True,hide_index=True)
        if page in ("History","Crop Monitoring"):
            st.download_button("Export displayed hardware samples",rows.to_csv(index=False),"live-rover.csv","text/csv")
