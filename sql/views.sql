CREATE OR REPLACE VIEW v_orders AS
WITH s AS (SELECT o.*, HOUR(ts) hr, HOUR(ts)<4 night, DATEDIFF(MAX(DATE(ts)) OVER(), '2026-09-28')+1 nights FROM orders o WHERE ts>='2026-09-28'),
n AS (SELECT s.*, SUM(night) OVER(PARTITION BY store_id) store_night_orders FROM s)
SELECT n.*, 0.22*(gmv-discount)+delivery_fee AS revenue,
 IF(night, 2300*nights/store_night_orders, 0) AS store_cost,
 0.22*(gmv-discount)+delivery_fee-rider_cost-7-IF(night, 2300*nights/store_night_orders, 0) AS cm
FROM n;
