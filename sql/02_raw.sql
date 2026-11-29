CREATE TABLE IF NOT EXISTS raw.loaded_files (
    file_name  text        NOT NULL,
    sha256     text        PRIMARY KEY,
    loaded_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.trips (
    source_file  text          NOT NULL,
    line_no      integer       NOT NULL,
    trip_id      text          NOT NULL,
    driver_id    text          NOT NULL,
    city         text          NOT NULL,
    requested_at timestamptz   NOT NULL,
    completed_at timestamptz       NULL,
    updated_at   timestamptz   NOT NULL,
    distance_km  numeric(10,2)     NULL,
    fare_pln     numeric(10,2)     NULL,
    status       text          NOT NULL,
    PRIMARY KEY (source_file, line_no)
);

CREATE TABLE IF NOT EXISTS raw.rejected (
    source_file  text    NOT NULL,
    line_no      integer NOT NULL,
    reason       text    NOT NULL,
    raw_row      jsonb   NOT NULL,
    PRIMARY KEY (source_file, line_no)
);