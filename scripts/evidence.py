"""Read selected stored outputs as plain text and tables, never as executable input."""
import json
import pandas as pd
from IPython.display import display

def reader(path):
    records = json.loads(path.read_text(encoding="utf-8"))

    def archived(key):
        print(f"Архів / Archive · {key}")
        for part in records[key]:
            if isinstance(part, str):
                print(part)
            else:
                display(pd.DataFrame(part["rows"], columns=part["columns"]))
    return archived
