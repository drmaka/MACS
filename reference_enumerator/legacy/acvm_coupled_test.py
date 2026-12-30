"""Synthetic coupled resource model; daily steps, no safety certification."""
def run(power_fail=False, controller_fail=False, staff_loss=False, cargo_day=None, repair_day=2, days=30):
    stocks = [120, 200, 60] # usable oxygen kg, water kg, battery kWh
    for t in range(days):
        repaired = t >= repair_day and not staff_loss
        power = 80 if power_fail and not repaired else 120
        load = 100 # kWh/day
        if power < load:
            stocks[2] -= load-power
        else:
            stocks[2] = min(60, stocks[2]+power-load)
        available = stocks[2] >= 0
        controller = not controller_fail or repaired
        if cargo_day == t: stocks[0] += 60
        stocks[0] += (80 if available and controller else 40)-84
        stocks[1] += (95 if available and controller else 70)-100
        if min(stocks) <= 0:
            return t+1, [i for i,x in zip(("oxygen","water","battery"),stocks) if x<=0]
    return None, []
CASES = {
    "baseline": {},
    "power loss": {"power_fail":True,"repair_day":99},
    "controller loss": {"controller_fail":True,"repair_day":99},
    "common mode": {"power_fail":True,"controller_fail":True,"repair_day":99},
    "early repair": {"power_fail":True,"controller_fail":True},
    "staff loss": {"power_fail":True,"controller_fail":True,"staff_loss":True},
    "early cargo": {"controller_fail":True,"repair_day":99,"cargo_day":2},
    "late cargo": {"controller_fail":True,"repair_day":99,"cargo_day":3},
}
if __name__ == "__main__":
    for name,kw in CASES.items(): print(name,run(**kw))
