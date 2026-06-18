CREATE KEYSPACE IF NOT EXISTS experiment
WITH replication = {
    'class':'SimpleStrategy',
    'replication_factor':1
};

USE experiment;

DROP TABLE IF EXISTS sensor_noindex;
DROP TABLE IF EXISTS sensor_2i;
DROP TABLE IF EXISTS sensor_sai;

--------------------------------------------------
-- NO INDEX
--------------------------------------------------

CREATE TABLE sensor_noindex (
    id UUID PRIMARY KEY,
    sensor_type INT,
    location INT,
    value DOUBLE,
    ts BIGINT
);

--------------------------------------------------
-- SECONDARY INDEX
--------------------------------------------------

CREATE TABLE sensor_2i (
    id UUID PRIMARY KEY,
    sensor_type INT,
    location INT,
    value DOUBLE,
    ts BIGINT
);

CREATE INDEX sensor_2i_location_idx
ON sensor_2i(location);

CREATE INDEX sensor_2i_type_idx
ON sensor_2i(sensor_type);

CREATE INDEX sensor_2i_value_idx
ON sensor_2i(value);

--------------------------------------------------
-- SAI
--------------------------------------------------

CREATE TABLE sensor_sai (
    id UUID PRIMARY KEY,
    sensor_type INT,
    location INT,
    value DOUBLE,
    ts BIGINT
);

CREATE CUSTOM INDEX sensor_sai_location_idx
ON sensor_sai(location)
USING 'StorageAttachedIndex';

CREATE CUSTOM INDEX sensor_sai_type_idx
ON sensor_sai(sensor_type)
USING 'StorageAttachedIndex';

CREATE CUSTOM INDEX sensor_sai_value_idx
ON sensor_sai(value)
USING 'StorageAttachedIndex';