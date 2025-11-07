import random
import datetime as dt
import pandas as pd

def simulate_profile(start_time, minutes=360, base_temp=6.0):
    """
    Create fake temperature data for one shipment.
    Each minute has slight random variation and occasional warm spikes.
    """
    t = start_time
    temp = base_temp
    data = []

    for i in range(minutes):
        # simulate a few phases
        if i < 120: target = 6             # in cold storage
        elif i < 180: target = 10          # loading into van
        elif i < 300: target = 14          # hot transport
        else: target = 7                   # delivered / cool again

        # small random fluctuation
        temp += 0.25 * (target - temp) + random.uniform(-0.3, 0.3)

        data.append({"ts": t.isoformat(timespec="minutes"), "t_c": round(temp, 2)})
        t += dt.timedelta(minutes=1)

    return pd.DataFrame(data)

if __name__ == "__main__":
    start = dt.datetime(2025, 11, 5, 9, 0)
    df = simulate_profile(start)
    df.to_csv("simulated.csv", index=False)
    print("✅ simulated.csv created with", len(df), "rows")
