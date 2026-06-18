import random
import uuid
import tempfile
import subprocess

NUM_ROWS = 100000

TABLES = [
    "sensor_noindex",
    "sensor_2i",
    "sensor_sai"
]

def generate_csv(path):

    with open(path, "w") as f:

        for _ in range(NUM_ROWS):

            row = [
                str(uuid.uuid4()),
                str(random.randint(1, 4)),
                str(random.randint(1, 8)),
                str(round(random.uniform(1, 100), 2)),
                str(random.randint(1, 1000000000))
            ]

            f.write(",".join(row) + "\n")


def import_table(csv_path, table):

    query = f"""
    COPY experiment.{table}
    (id, sensor_type, location, value, ts)
    FROM '{csv_path}'
    WITH DELIMITER=',';
    """

    subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "cassandra1",
            "cqlsh"
        ],
        input=query,
        text=True,
        check=True
    )


if __name__ == "__main__":

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".csv",
        mode="w"
    ) as tmp:

        csv_path = tmp.name

    generate_csv(csv_path)

    subprocess.run([
        "docker",
        "cp",
        csv_path,
        "cassandra1:/tmp/data.csv"
    ], check=True)

    for table in TABLES:

        print(f"Loading {table}")

        import_table(
            "/tmp/data.csv",
            table
        )

    print("Done")