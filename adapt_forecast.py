from pathlib import Path
import ast
p = Path(__file__).resolve().parent / "forecast_dashboard.py"
s = p.read_text()
if 'DATA = Path(__file__).resolve().parent / "data"' in s:
    print("Already adapted.")
    raise SystemExit(0)
for name in ("global_compute_forecast.csv", "country_compute_forecast.csv", "datacenter_forecast.csv"):
    for quote in ('"', "'"):
        s = s.replace(quote + name + quote, 'DATA / ' + quote + name + quote)
if 'DATA = Path(__file__).resolve().parent / "data"' not in s:
    s = 'from pathlib import Path\nDATA = Path(__file__).resolve().parent / "data"\n' + s
ast.parse(s)
p.write_text(s)
print("Forecast paths adapted.")
