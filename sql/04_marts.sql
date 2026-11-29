CREATE OR REPLACE VIEW mart.completed_trips AS
SELECT
    t.trip_id,
    t.driver_id,
    t.city,
    (t.completed_at AT TIME ZONE 'Europe/Warsaw')::date AS business_date,
    t.fare_pln,
    round(t.fare_pln * (1 - COALESCE(d.commission_rate, 0.25)), 2) AS payout_pln
FROM core.trips t
LEFT JOIN core.drivers d ON d.driver_id = t.driver_id
WHERE t.status = 'completed';

CREATE OR REPLACE VIEW mart.daily_city_revenue AS
SELECT
    business_date,
    city,
    count(*)        AS completed_trips,
    sum(fare_pln)   AS revenue_pln
FROM mart.completed_trips
GROUP BY business_date, city;

CREATE OR REPLACE VIEW mart.driver_payouts AS
SELECT
    business_date,
    driver_id,
    count(*)        AS completed_trips,
    sum(fare_pln)   AS gross_pln,
    sum(payout_pln) AS payout_pln
FROM mart.completed_trips
GROUP BY business_date, driver_id;

CREATE OR REPLACE VIEW mart.driver_leaderboard AS
SELECT
    business_date,
    city,
    driver_id,
    payout_pln,
    rank() OVER (PARTITION BY business_date, city ORDER BY payout_pln DESC) AS rank_in_city
FROM (
    SELECT business_date, city, driver_id, sum(payout_pln) AS payout_pln
    FROM mart.completed_trips
    GROUP BY business_date, city, driver_id
) p;