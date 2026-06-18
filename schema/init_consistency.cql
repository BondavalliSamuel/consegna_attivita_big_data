CREATE KEYSPACE IF NOT EXISTS experiment
WITH replication = {
    'class':'SimpleStrategy',
    'replication_factor':3
};

USE experiment;

CREATE TABLE IF NOT EXISTS sensor_data(
    id UUID PRIMARY KEY,
    value INT
);