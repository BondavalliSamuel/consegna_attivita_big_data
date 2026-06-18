import os
import csv
import time
import random
import uuid
import subprocess

from cassandra.cluster import Cluster

def start_cluster():

    cmd = [
        "docker",
        "compose",
        "-f",
        "docker/docker_compose_sai.yaml",
        "up",
        "-d"
    ]

    subprocess.run(cmd, check=True)

    print("Cluster avviato")

def wait_for_node():

    while True:

        result = subprocess.run(
            [
                "docker",
                "exec",
                "cassandra1",
                "nodetool",
                "status"
            ],
            capture_output=True,
            text=True
        )

        if "UN" in result.stdout:
            print("Nodo pronto")
            return

        print("Attendo Cassandra...")
        time.sleep(10)

def execute_schema():

    cmd = [
        "docker",
        "exec",
        "-i",
        "cassandra1",
        "cqlsh"
    ]

    with open("schema/init_sai.cql") as f:

        subprocess.run(
            cmd,
            stdin=f,
            check=True
        )

    print("Schema creato")

def get_session():

    cluster = Cluster(["127.0.0.1"])

    session = cluster.connect()

    session.set_keyspace("experiment")

    return session

SENSOR_TYPES = [
    "temperature",
    "humidity",
    "pressure",
    "co2"
]

LOCATIONS = [
    "Rome",
    "Milan",
    "Turin",
    "Naples",
    "Bologna",
    "Florence",
    "Venice",
    "Palermo"
]

def load_table(session, table_name, rows):

    query = session.prepare(f"""
        INSERT INTO {table_name}
        (
            id,
            sensor_type,
            location,
            value,
            ts
        )
        VALUES
        (?, ?, ?, ?, ?)
    """)

    start = time.perf_counter()

    for _ in range(rows):

        session.execute(
            query,
            (
                uuid.uuid4(),
                random.choice(SENSOR_TYPES),
                random.choice(LOCATIONS),
                random.uniform(0, 100),
                int(time.time())
            )
        )

    elapsed = time.perf_counter() - start

    throughput = rows / elapsed

    return elapsed, throughput

def benchmark_writes(session):

    results = []

    tables = [
        "sensor_noindex",
        "sensor_2i",
        "sensor_sai"
    ]

    for table in tables:

        print(f"\nCaricamento {table}")

        elapsed, throughput = load_table(
            session,
            table,
            100000
        )

        results.append(
            [
                table,
                elapsed,
                throughput
            ]
        )

    return results

def benchmark_query(session, query, repetitions=30):

    timings = []

    for _ in range(repetitions):

        start = time.perf_counter()

        list(session.execute(query))

        timings.append(
            time.perf_counter() - start
        )

    avg = sum(timings) / len(timings)

    return avg

def benchmark_reads(session):

    results = []

    queries = {

        "2i_location":
        """
        SELECT * FROM sensor_2i
        WHERE location='Rome'
        """,

        "sai_location":
        """
        SELECT * FROM sensor_sai
        WHERE location='Rome'
        """,

        "2i_multi":
        """
        SELECT * FROM sensor_2i
        WHERE location='Rome'
        AND sensor_type='temperature'
        """,

        "sai_multi":
        """
        SELECT * FROM sensor_sai
        WHERE location='Rome'
        AND sensor_type='temperature'
        """,

        "sai_range":
        """
        SELECT * FROM sensor_sai
        WHERE value > 80
        """
    }

    for name, query in queries.items():

        avg = benchmark_query(
            session,
            query
        )

        results.append(
            [
                name,
                avg
            ]
        )

    return results

def get_table_stats():

    result = subprocess.run(
        [
            "docker",
            "exec",
            "cassandra1",
            "nodetool",
            "tablestats",
            "experiment"
        ],
        capture_output=True,
        text=True
    )

    return result.stdout

def save_csv(path, rows, header):

    os.makedirs(
        os.path.dirname(path),
        exist_ok=True
    )

    with open(path, "w", newline="") as f:

        writer = csv.writer(f)

        writer.writerow(header)

        writer.writerows(rows)

if __name__ == "__main__":

    start_cluster()

    wait_for_node()

    execute_schema()

    session = get_session()

    write_results = benchmark_writes(session)

    save_csv(
        "results/write_results.csv",
        write_results,
        [
            "table",
            "elapsed_sec",
            "throughput_ops_sec"
        ]
    )

    read_results = benchmark_reads(session)

    save_csv(
        "results/read_results.csv",
        read_results,
        [
            "query",
            "avg_latency_sec"
        ]
    )

    with open(
        "results/tablestats.txt",
        "w"
    ) as f:

        f.write(
            get_table_stats()
        )

    print("Benchmark completato")