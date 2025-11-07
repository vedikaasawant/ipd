from fastapi import FastAPI, UploadFile
from datetime import datetime
import io, csv, math, pandas as pd
import matplotlib.pyplot as plt
import os

app = FastAPI(title="ThermaSure – Temperature Exposure Checker")

# make a folder for output graphs
os.makedirs("uploads", exist_ok=True)

# ------------------ helper functions ------------------

def minutes_above_threshold(samples, threshold):
    """Return total minutes temperature stayed above threshold"""
    samples = sorted(samples, key=lambda x: x[0])
    total = 0.0
    for i in range(1, len(samples)):
        t0, x0 = samples[i-1]
        t1, x1 = samples[i]
        dt_min = (t1 - t0).total_seconds() / 60.0
        if x0 <= threshold and x1 <= threshold:
            frac = 0
        elif x0 >= threshold and x1 >= threshold:
            frac = 1
        else:
            alpha = (threshold - x0) / (x1 - x0)
            above = 1 if x1 > x0 else 0
            frac = (1 - alpha) if above else alpha
            frac = max(0, min(1, frac))
        total += frac * dt_min
    return total

def mkt(samples, Ea_kJ=83.144):
    """Mean Kinetic Temperature (°C)"""
    R = 8.314
    Ea = Ea_kJ * 1000
    exps = [math.exp(-Ea / (R * (t + 273.15))) for _, t in samples]
    Tk = -Ea / (R * math.log(sum(exps) / len(exps)))
    return Tk - 273.15

# ------------------ API routes ------------------

@app.get("/")
def home():
    return {"message": "Welcome to ThermaSure! Upload a CSV at /docs"}

@app.post("/analyze/")
async def analyze(file: UploadFile, temp_limit: float = 8.0, max_minutes: int = 60):
    """Upload CSV with columns: ts (ISO time), t_c (temperature °C)"""
    content = await file.read()
    f = io.StringIO(content.decode())
    df = pd.read_csv(f)
    samples = [(datetime.fromisoformat(row["ts"]), float(row["t_c"])) for _, row in df.iterrows()]

    max_temp = max(t for _, t in samples)
    minutes = minutes_above_threshold(samples, temp_limit)
    mkt_c = mkt(samples)

    if max_temp > temp_limit + 2 or minutes > max_minutes:
        status = "DISCARD"
    elif mkt_c > temp_limit + 4:
        status = "WARNING"
    else:
        status = "OK"

    # create graph
    plt.figure(figsize=(8,3))
    plt.plot(df["ts"], df["t_c"], label="Temperature (°C)")
    plt.axhline(y=temp_limit, color='r', linestyle='--', label=f'Limit {temp_limit}°C')
    plt.xlabel("Time"); plt.ylabel("Temperature °C")
    plt.legend(); plt.tight_layout()
    graph_path = f"uploads/{file.filename}.png"
    plt.savefig(graph_path)
    plt.close()

    return {
        "max_temp": round(max_temp,2),
        "minutes_above": round(minutes,1),
        "mkt": round(mkt_c,2),
        "status": status,
        "graph_file": graph_path
    }
from fastapi.responses import FileResponse

@app.get("/dashboard")
def dashboard():
    return FileResponse("index.html")
