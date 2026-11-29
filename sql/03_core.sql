CREATE TABLE IF NOT EXISTS core.cities (
    city        text PRIMARY KEY,
    voivodeship text NOT NULL
);

CREATE TABLE IF NOT EXISTS core.drivers (
    driver_id       text         PRIMARY KEY,
    name            text         NOT NULL,
    home_city       text         NOT NULL,
    commission_rate numeric(5,4) NOT NULL,
    joined_at       date         NOT NULL
);

CREATE TABLE IF NOT EXISTS core.trips (
    trip_id      text          PRIMARY KEY,
    driver_id    text          NOT NULL,
    city         text          NOT NULL,
    requested_at timestamptz   NOT NULL,
    completed_at timestamptz   NULL,
    updated_at   timestamptz   NOT NULL,
    distance_km  numeric(10,2) NULL,
    fare_pln     numeric(10,2) NULL,
    status       text          NOT NULL
);