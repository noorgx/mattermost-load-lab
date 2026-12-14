"""users.json -> users.csv (username,channel_id) for the JMeter CSV Data Set."""
import csv, json, pathlib, sys
seed = json.loads(pathlib.Path(sys.argv[1]).read_text())
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f)
    for u in seed["users"]:
        w.writerow([u["username"], u["channels"][0]])
