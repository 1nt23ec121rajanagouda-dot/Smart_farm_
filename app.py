import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from live_ui import live_view
from datetime import datetime, timedelta

st.set_page_config(page_title="SmartFarm AI", page_icon="🌿", layout="wide")

st.markdown("""
<style>
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.block-container {padding-top:1.35rem;padding-bottom:2rem;max-width:1450px;}
[data-testid="stSidebar"] {background:#10251d;}
[data-testid="stSidebar"] * {color:#edf6ef !important;}
.hero {background:linear-gradient(115deg,#102f23,#1c5638 58%,#3d8053);border-radius:20px;padding:25px 28px;color:white;margin-bottom:17px;}
.hero .kicker {font-size:11px;letter-spacing:2px;color:#b8ddc3;font-weight:700;}
.hero h1 {font-family:Manrope,sans-serif;font-size:29px;margin:7px 0;color:white;}
.hero p {color:#d9ebdf;margin:0;}
.section {font-family:Manrope,sans-serif;font-size:19px;font-weight:800;color:#173c2a;margin:6px 0 12px;}
.metric {background:white;border:1px solid #e4ece6;border-radius:15px;padding:14px 16px;min-height:100px;}
.metric-label {font-size:11px;color:#68796e;font-weight:700;letter-spacing:.5px;}
.metric-value {font-family:Manrope,sans-serif;font-size:27px;font-weight:800;color:#173c2a;margin-top:4px;}
.metric-note {font-size:11px;color:#7d8b81;}
.info-card {background:#f2f7f3;border:1px solid #e2ece4;border-radius:14px;padding:15px 17px;}
[data-testid="stMetric"] {background:white;border:1px solid #e4ece6;padding:12px 14px;border-radius:13px;}
.stButton>button {border-radius:10px;font-weight:600;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def demo_data():
    rng=np.random.default_rng(24); n=42; now=datetime.now()
    status=np.array(["Control"]*29+["Water-Deficit"]*13); rng.shuffle(status)
    probs=[float(rng.uniform(.08,.46)) if s=="Control" else float(rng.uniform(.56,.94)) for s in status]
    return pd.DataFrame({
        "timestamp":[now-timedelta(hours=2*i) for i in range(n)],
        "plant_id":[f"PLANT-{i+1:03d}" for i in range(n)],
        "latitude":13.08+rng.normal(0,.002,n),"longitude":77.57+rng.normal(0,.002,n),
        "stress_probability":probs,"status":status,
        "red":rng.uniform(.1,1,n),"green":rng.uniform(.1,1,n),"nir":rng.uniform(.1,1,n)
    }).sort_values("timestamp",ascending=False)

def classify(p,t):
    return "Water-Deficit" if float(p)>=t else "Control"

st.sidebar.markdown("# 🌿 SmartFarm AI")
st.sidebar.caption("AI-DRIVEN SMART FARM MONITORING")
st.sidebar.markdown("---")
page=st.sidebar.radio("PROJECT NAVIGATION",[
    "Overview","Crop Monitoring","AI Predictions","Model Performance",
    "Threshold Engine","Stress Map","Sensor Analytics","History"
])
st.sidebar.markdown("---")
mode=st.sidebar.selectbox("Data source",["Demonstration","CSV dataset","Live rover"])
upload=st.sidebar.file_uploader("Upload CSV data",type=["csv"]) if mode=="CSV dataset" else None
threshold=st.sidebar.slider("Preview threshold",.05,.95,.50,.05) if mode!="Live rover" else None
st.sidebar.caption("Academic demonstration prototype")
if mode=="Live rover":
    st.markdown('<div class="hero"><div class="kicker">RJ ROVER · FIELD CONSOLE</div><h1>SmartFarm AI Monitoring System</h1><p>AS7341 spectral sensing and GPS monitoring</p></div>',unsafe_allow_html=True)
    if page not in ("Threshold Engine","Model Performance"):
        st.subheader(page)
        live_view(page)
        st.stop()
    st.info("Historical project reference. Live predictions await a validated AS7341 model.")
if mode=="CSV dataset" and upload is None:
    st.info("Select a CSV file in the sidebar.")
    st.stop()


if upload:
    try:
        df=pd.read_csv(upload)
        df.columns=[str(c).strip().lower().replace(" ","_") for c in df.columns]
        source="Uploaded dataset"
    except Exception as e:
        st.error(f"Unable to read CSV: {e}")
        st.stop()
elif mode=="Live rover":
    df=pd.DataFrame()
    source="Historical project reference"
else:
    df=demo_data()
    source="Illustrative demo dataset"

prob=next((c for c in ["stress_probability","probability","stress_score"] if c in df.columns),None)
if prob:
    df[prob]=pd.to_numeric(df[prob],errors="coerce")
    df=df[df[prob].between(0,1)].copy()
    df["stress_probability"]=df[prob].clip(0,1)
    df["status"]=df["stress_probability"].apply(lambda x:classify(x,threshold))
if "status" in df:
    df["status"]=df["status"].replace({"Healthy":"Control","Stressed":"Water-Deficit"})
if "plant_id" not in df:
    df["plant_id"]=[f"RECORD-{i+1:03d}" for i in range(len(df))]
if "timestamp" in df:
    df["timestamp"]=pd.to_datetime(df["timestamp"],errors="coerce")

total=len(df)
healthy=int((df.get("status",pd.Series(dtype=str))=="Control").sum())
stressed=int((df.get("status",pd.Series(dtype=str))=="Water-Deficit").sum())
health_pct=healthy/total*100 if total else 0

st.markdown("""<div class="hero">
<div class="kicker">SMART AGRICULTURE • SPECTRAL SENSING • MACHINE LEARNING</div>
<h1>SmartFarm AI Monitoring System</h1>
<p>Mobile rover-based crop monitoring and AI-assisted stress prediction</p>
</div>""",unsafe_allow_html=True)
st.caption(f"Data source: **{source}**  ·  Updated {datetime.now().strftime('%d %b %Y · %I:%M %p')}")

if page=="Overview":
    st.markdown('<div class="section">Farm overview</div>',unsafe_allow_html=True)
    cols=st.columns(4)
    items=[("PLANTS / RECORDS",total,"Current dataset"),("CONTROL",healthy,"Classified Control"),
           ("WATER-DEFICIT",stressed,"Classified Water-Deficit"),("XGBOOST ACCURACY","82.81%","Project dataset result")]
    for c,(label,value,note) in zip(cols,items):
        c.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
    st.write("")
    left,right=st.columns([1,1.2],gap="large")
    with left:
        st.markdown('<div class="section">Crop health distribution</div>',unsafe_allow_html=True)
        if total and "status" in df:
            counts=df["status"].value_counts().rename_axis("Condition").reset_index(name="Records")
            fig=px.pie(counts,names="Condition",values="Records",hole=.66,color="Condition",
                color_discrete_map={"Control":"#3d9660","Water-Deficit":"#e59a45"})
            fig.update_traces(textposition="outside",textinfo="label+percent",marker=dict(line=dict(color="white",width=3)))
            fig.update_layout(height=300,margin=dict(t=15,b=15,l=10,r=10),showlegend=False)
            st.plotly_chart(fig,use_container_width=True)
    with right:
        st.markdown('<div class="section">Recent monitoring records</div>',unsafe_allow_html=True)
        show=[c for c in ["timestamp","plant_id","status","stress_probability"] if c in df]
        st.dataframe(df[show].head(8),use_container_width=True,hide_index=True,height=300)
    st.markdown('<div class="info-card"><b>Project workflow</b><br>4WD rover → ESP32 → spectral sensing → preprocessing → machine-learning classification → location-based visualization.</div>',unsafe_allow_html=True)
    st.caption("Model accuracy is the reported Phase-1 full-band dataset result. Choose Live rover for hardware telemetry.")

elif page=="Crop Monitoring":
    st.markdown('<div class="section">Crop monitoring</div>',unsafe_allow_html=True)
    q=st.text_input("Search plant or record ID",placeholder="e.g. PLANT-004")
    view=df.copy()
    if q: view=view[view.plant_id.astype(str).str.contains(q,case=False,na=False,regex=False)]
    if "status" in view:
        filters=st.multiselect("Filter condition",["Control","Water-Deficit"],default=["Control","Water-Deficit"])
        view=view[view.status.isin(filters)]
    st.caption(f"{len(view)} records found")
    st.dataframe(view,use_container_width=True,hide_index=True)
    st.download_button("Download crop records",view.to_csv(index=False),"crop_records.csv","text/csv")

elif page=="AI Predictions":
    st.markdown('<div class="section">AI prediction results</div>',unsafe_allow_html=True)
    st.write("This page displays probability values supplied in the uploaded dataset.")
    if "stress_probability" in df:
        pred=df[["plant_id","stress_probability"]].copy()
        pred["predicted_condition"]=pred.stress_probability.apply(lambda x:classify(x,threshold))
        pred["probability_%"]=(pred.stress_probability*100).round(1)
        st.dataframe(pred,use_container_width=True,hide_index=True)
        fig=px.histogram(pred,x="stress_probability",color="predicted_condition",nbins=12,
            color_discrete_map={"Control":"#3d9660","Water-Deficit":"#e59a45"})
        fig.add_vline(x=threshold,line_dash="dash",line_color="#263f31",annotation_text=f"Threshold {threshold:.2f}")
        fig.update_layout(height=300,margin=dict(t=20,b=20),legend_title="")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Upload a CSV containing stress_probability (0–1) to display model probabilities.")
    st.caption("The trained SVM / Random Forest / XGBoost inference pipeline is not connected to this frontend yet.")

elif page=="Model Performance":
    st.markdown('<div class="section">Machine-learning model performance</div>',unsafe_allow_html=True)
    st.markdown("The Phase-2 presentation reports that **XGBoost achieved the highest dataset accuracy of 82.81%**.")
    st.metric("Best reported model","XGBoost","Highest accuracy among evaluated models")
    st.metric("XGBoost dataset accuracy","82.81%")
    st.table(pd.DataFrame({"Phase-1 model":["SVM","Random Forest","XGBoost"],"Reported accuracy (%)":[81.21,82.55,82.81]}))
    st.markdown("**Algorithms evaluated**")
    st.markdown("- **SVM:** Support Vector Machine")
    st.markdown("- **Random Forest:** Ensemble of decision trees")
    st.markdown("- **XGBoost:** Gradient-boosted decision trees")
    st.caption("Do not interpret the 82.81% dataset accuracy as live field accuracy.")

elif page=="Threshold Engine":
    st.markdown('<div class="section">Self-learning threshold engine</div>',unsafe_allow_html=True)
    st.write("Simulation-based validation results reported in the Phase-2 presentation.")
    a,b,c=st.columns(3)
    a.metric("Historical records","240")
    b.metric("Initial threshold","0.50")
    c.metric("Optimized threshold","0.10")
    st.markdown("#### Validation results")
    chart=pd.DataFrame({
        "Metric":["Accuracy","Stress detection recall"],
        "Before":[72.5,45.0],
        "After":[85.5,76.0]
    }).melt(id_vars="Metric",var_name="Stage",value_name="Percentage")
    fig=px.bar(chart,x="Metric",y="Percentage",color="Stage",barmode="group",text="Percentage",
        color_discrete_map={"Before":"#9aa99e","After":"#3d9660"})
    fig.update_traces(texttemplate="%{text:.1f}%",textposition="outside")
    fig.update_layout(yaxis_title="Percentage (%)",yaxis_range=[0,100],height=360,legend_title="")
    st.plotly_chart(fig,use_container_width=True)
    st.info("The engine uses historical spectral data and validated plant-stress outcomes to adjust the classification threshold. Invalid or insufficient data is rejected, and the previous threshold is retained.")
    st.warning("These are simulation-based prototype results, not live field-validation results.")

elif page=="Stress Map":
    st.markdown('<div class="section">Location-based crop-stress map</div>',unsafe_allow_html=True)
    if {"latitude","longitude"}.issubset(df.columns):
        m=df.copy()
        m["latitude"]=pd.to_numeric(m.latitude,errors="coerce")
        m["longitude"]=pd.to_numeric(m.longitude,errors="coerce")
        m=m[m.latitude.between(-90,90) & m.longitude.between(-180,180)]
        if len(m):
            st.map(m,latitude="latitude",longitude="longitude",size=40)
            st.caption("Map points use uploaded GPS coordinates. Demo coordinates are illustrative.")
        else: st.warning("No valid GPS coordinates found.")
    else: st.warning("Upload latitude and longitude columns to display GPS locations.")

elif page=="Sensor Analytics":
    st.markdown('<div class="section">Spectral sensor analytics</div>',unsafe_allow_html=True)
    bands=[c for c in df if c in ["red","green","nir"] or c.startswith("band_") or c.startswith("ch")]
    if bands:
        vals=df[bands].apply(pd.to_numeric,errors="coerce")
        fig=go.Figure()
        for col in bands: fig.add_trace(go.Scatter(y=vals[col],mode="lines+markers",name=col))
        fig.update_layout(height=380,xaxis_title="Sample index",yaxis_title="Sensor reading",hovermode="x unified")
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(vals.describe().T,use_container_width=True)
    else: st.info("Expected spectral columns: red, green, nir, band_1... or ch1...ch18.")

elif page=="History":
    st.markdown('<div class="section">Prediction history</div>',unsafe_allow_html=True)
    hist=df.sort_values("timestamp",ascending=False) if "timestamp" in df else df
    st.dataframe(hist,use_container_width=True,hide_index=True)
    st.download_button("Export history as CSV",hist.to_csv(index=False),"prediction_history.csv","text/csv")

st.markdown("---")
st.caption("SMARTFARM AI | Phase-2 frontend prototype | Validate model predictions with actual field observations.")
