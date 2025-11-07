import streamlit as st
import pandas as pd
import math, datetime as dt
import matplotlib.pyplot as plt

# ---------- Helper functions ----------
def minutes_above_threshold(samples, threshold):
    samples = sorted(samples, key=lambda x: x[0])
    total = 0.0
    for i in range(1, len(samples)):
        t0, x0 = samples[i-1]
        t1, x1 = samples[i]
        dt_min = (t1 - t0).total_seconds()/60.0
        if x0 <= threshold and x1 <= threshold:
            frac = 0
        elif x0 >= threshold and x1 >= threshold:
            frac = 1
        else:
            alpha = (threshold - x0)/(x1 - x0)
            above = 1 if x1 > x0 else 0
            frac = (1-alpha) if above else alpha
            frac = max(0, min(1, frac))
        total += frac*dt_min
    return total

def mkt(samples, Ea_kJ=83.144):
    R = 8.314
    Ea = Ea_kJ * 1000
    exps = [math.exp(-Ea / (R * (t + 273.15))) for _, t in samples]
    Tk = -Ea / (R * math.log(sum(exps)/len(exps)))
    return Tk - 273.15

# ---------- Streamlit UI ----------
st.set_page_config(page_title="ThermaSure Dashboard", page_icon="🌡️", layout="centered")

st.title("🌡️ ThermaSure – Temperature Exposure Checker")
st.markdown("Upload your shipment's temperature log to analyze exposure and product safety.")

uploaded_file = st.file_uploader("Choose a CSV file", type=["csv"])
temp_limit = st.number_input("Temperature limit (°C)", 0.0, 50.0, 8.0)
max_minutes = st.number_input("Maximum safe minutes above limit", 0, 600, 60)

if uploaded_file:
    df = pd.read_csv(uploaded_file)
    df['ts'] = pd.to_datetime(df['ts'])
    samples = list(zip(df['ts'], df['t_c']))

    max_temp = max(df['t_c'])
    minutes = minutes_above_threshold(samples, temp_limit)
    mkt_c = mkt(samples)

    # Decision
    if max_temp > temp_limit + 2 or minutes > max_minutes:
        status = "DISCARD"
        color = "red"
        emoji = "❌"
    elif mkt_c > temp_limit + 4:
        status = "WARNING"
        color = "orange"
        emoji = "⚠️"
    else:
        status = "OK"
        color = "green"
        emoji = "✅"

    st.markdown("---")
    st.subheader("📊 Analysis Results")
    st.markdown(f"""
    **Maximum Temperature:** {max_temp:.2f} °C  
    **Minutes Above {temp_limit}°C:** {minutes:.1f}  
    **Mean Kinetic Temperature:** {mkt_c:.2f} °C  
    **Status:** <span style='color:{color}; font-weight:bold'>{emoji} {status}</span>
    """, unsafe_allow_html=True)

    progress = min(minutes / max_minutes, 1.0)
    st.progress(progress)

    # Chart
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(df['ts'], df['t_c'], label="Temperature (°C)", color="#0d6efd")
    ax.axhline(y=temp_limit, color='r', linestyle='--', label=f'Limit {temp_limit}°C')
    ax.set_xlabel("Time")
    ax.set_ylabel("Temperature (°C)")
    ax.legend()
    st.pyplot(fig)

    st.success("Analysis completed successfully!")

else:
    st.info("Please upload a CSV file to begin analysis.")
