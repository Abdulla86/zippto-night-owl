-- Q1
SELECT COUNT(*) delivered FROM orders;
-- Q2
SELECT city, SUM(gmv-refund) net_gmv FROM v_orders GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT 100*AVG(night) night_share_pct FROM v_orders;
-- Q4
SELECT night, AVG(gmv) aov FROM v_orders GROUP BY night;
-- Q5
SELECT night, 100*AVG(delivered_minutes<=promised_minutes) on_time_pct FROM v_orders GROUP BY night;
-- Q6
SELECT night, AVG(cm) cm_per_order, AVG(cm-refund) cm_after_refunds FROM v_orders GROUP BY night;
-- Q7
SELECT city, AVG(cm) cm FROM v_orders WHERE night GROUP BY city ORDER BY cm;
-- Q8
SELECT 100*AVG(c>=2) repeat_pct FROM (SELECT customer_id, COUNT(*) c FROM v_orders WHERE night GROUP BY customer_id) t;
-- Q9
SELECT night, 100*SUM(refund)/SUM(gmv) refund_pct FROM v_orders GROUP BY night;
-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) duplicates FROM orders_raw;
-- Q11
SELECT COUNT(*) utc_rows FROM orders_raw WHERE created_at LIKE '%Z';
-- Q12
WITH g AS (SELECT e.experiment_group grp, COUNT(o.order_id)/COUNT(DISTINCT e.customer_id) per_user FROM experiment_assignment e LEFT JOIN v_orders o ON o.customer_id=e.customer_id AND o.night GROUP BY grp)
SELECT f.per_user free_delivery, c.per_user control, 100*(f.per_user/c.per_user-1) lift_pct FROM g f JOIN g c ON f.grp='free_delivery' AND c.grp='control';
