import subprocess
import time
import sys
import csv
import os
from datetime import datetime
import uuid

# -----------------------------
# Parametri
# -----------------------------

NUM_INSERTS = 100000

if len(sys.argv) != 3:
    print("Usage:")
    print("python consistency_test.py <ONE|QUORUM|ALL> <scenario>")
    print("Example:")
    print("python consistency_test.py ONE all_nodes")
    print("python consistency_test.py ALL node_down")
    sys.exit(1)

cl_string = sys.argv[1].upper()
scenario = sys.argv[2]

VALID_CL = ["ONE", "QUORUM", "ALL"]

if cl_string not in VALID_CL:
    print(f"Consistency Level non valido: {cl_string}")
    sys.exit(1)

# -----------------------------
# Creazione file CQL
# -----------------------------

os.makedirs("temp", exist_ok=True)

cql_file = f"temp/{cl_string.lower()}_test.cql"

with open(cql_file, "w") as f:

    f.write(f"CONSISTENCY {cl_string};\n\n")

    for i in range(NUM_INSERTS):

        uid = uuid.uuid4()

        f.write(
            f"INSERT INTO experiment.sensor_data "
            f"(id, value) "
            f"VALUES ({uid}, {i});\n"
        )

# -----------------------------
# Pulizia tabella
# -----------------------------

subprocess.run(
    [
        "docker",
        "exec",
        "cassandra1",
        "cqlsh",
        "-e",
        "TRUNCATE experiment.sensor_data;"
    ],
    capture_output=True,
    text=True
)

# -----------------------------
# Esecuzione test
# -----------------------------

print(f"\nTesting CL={cl_string}")
print(f"Scenario={scenario}")
print(f"Inserts={NUM_INSERTS}")

start_time = time.time()

with open(cql_file, "r") as cql_input:

    result = subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "cassandra1",
            "cqlsh"
        ],
        stdin=cql_input,
        capture_output=True,
        text=True
    )

elapsed = time.time() - start_time

success = result.returncode == 0

# -----------------------------
# Output
# -----------------------------

print("\nRESULTS")
print("--------------------")
print(f"Consistency Level : {cl_string}")
print(f"Scenario          : {scenario}")
print(f"Success           : {success}")
print(f"Time (s)          : {elapsed:.3f}")

if success:
    ops = NUM_INSERTS / elapsed
    print(f"Ops/sec           : {ops:.2f}")
else:
    ops = 0
    print("\nSTDERR:")
    print(result.stderr)

# -----------------------------
# Salvataggio CSV
# -----------------------------

os.makedirs("results", exist_ok=True)

csv_file = "results/results.csv"

file_exists = os.path.isfile(csv_file)

with open(csv_file, mode="a", newline="") as file:

    writer = csv.writer(file)

    if not file_exists:

        writer.writerow([
            "timestamp",
            "scenario",
            "consistency_level",
            "num_inserts",
            "time_seconds",
            "ops_per_second",
            "success"
        ])

    writer.writerow([
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        scenario,
        cl_string,
        NUM_INSERTS,
        round(elapsed, 3),
        round(ops, 2),
        success
    ])

print(f"\nResults saved to {csv_file}")