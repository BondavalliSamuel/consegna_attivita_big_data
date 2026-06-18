import os
import time
import subprocess


def run(cmd):

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=True
    )

    return result.stdout


def start_cluster():

    run([
        "docker",
        "compose",
        "-f",
        "docker/docker_compose_sai.yaml",
        "up",
        "-d"
    ])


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
            return

        print("Waiting Cassandra...")
        time.sleep(10)


def execute_schema():

    with open("schema/init_sai.cql") as f:

        subprocess.run(
            [
                "docker",
                "exec",
                "-i",
                "cassandra1",
                "cqlsh"
            ],
            stdin=f,
            check=True
        )


def benchmark_query(query, repetitions=50):

    query = " ".join(
        line.strip()
        for line in query.strip().splitlines()
    )

    timings = []

    for _ in range(repetitions):

        start = time.perf_counter()

        result = subprocess.run(
            [
                "docker",
                "exec",
                "cassandra1",
                "cqlsh",
                "-e",
                query
            ],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:

            print("Query failed:")
            print(query)
            print(result.stderr)

            return None

        timings.append(
            time.perf_counter() - start
        )

    return sum(timings) / len(timings)

def save_file(path, content):

    os.makedirs(
        os.path.dirname(path),
        exist_ok=True
    )

    with open(path, "w", encoding="utf8") as f:
        f.write(content)


def get_tablestats():

    return run([
        "docker",
        "exec",
        "cassandra1",
        "nodetool",
        "tablestats",
        "experiment"
    ])


def get_counts():

    tables = [
        "sensor_noindex",
        "sensor_2i",
        "sensor_sai"
    ]

    result = ""

    for table in tables:

        out = run([
            "docker",
            "exec",
            "cassandra1",
            "cqlsh",
            "-e",
            f"SELECT COUNT(*) FROM experiment.{table};"
        ])

        result += f"\n{'=' * 50}\n"
        result += f"{table}\n"
        result += out
        result += "\n"

    return result


if __name__ == "__main__":

    print("Starting cluster...")
    start_cluster()

    print("Waiting for node...")
    wait_for_node()

    print("Creating schema...")
    execute_schema()

    print("Loading benchmark dataset...")
    subprocess.run(
        ["python", "scripts/load_data.py"],
        check=True
    )

    queries = {

        "2i_location":
        """
        SELECT * FROM experiment.sensor_2i
        WHERE location = 1
        """,

        "sai_location":
        """
        SELECT * FROM experiment.sensor_sai
        WHERE location = 1
        """,

        "2i_multi":
        """
        SELECT * FROM experiment.sensor_2i
        WHERE location = 1
        AND sensor_type = 1
        """,

        "sai_multi":
        """
        SELECT * FROM experiment.sensor_sai
        WHERE location = 1
        AND sensor_type = 1
        """,

        "2i_range":
        """
        SELECT * FROM experiment.sensor_2i
        WHERE value > 80
        """,

        "sai_range":
        """
        SELECT * FROM experiment.sensor_sai
        WHERE value > 80
        """
    }

    print("Running query benchmarks...")

    for name, query in queries.items():

        print(f"Benchmarking {name}")

        avg = benchmark_query(
            query,
            repetitions=50
        )

        if avg is None:

            save_file(
                f"results/{name}.txt",
                "QUERY_NOT_SUPPORTED"
            )

        else:

            save_file(
                f"results/{name}.txt",
                str(avg)
            )

    print("Flushing SSTables...")

    run([
        "docker",
        "exec",
        "cassandra1",
        "nodetool",
        "flush"
    ])

    print("Saving table statistics...")

    save_file(
        "results/tablestats.txt",
        get_tablestats()
    )

    print("Saving row counts...")

    save_file(
        "results/counts.txt",
        get_counts()
    )

    print("Benchmark completed")