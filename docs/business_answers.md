# Business answers

Money is in INR. "night = 1" is 00:00-03:59 IST. Q1, Q10, Q11 use all 16 weeks; the rest use delivered orders since 28 Sep 2026. Denominators are shown by each query (views in sql/views.sql).

## Q1
[{"delivered":316981}]
```sql
SELECT COUNT(*) delivered FROM orders;
```

## Q2
[{"city":"Bengaluru","net_gmv":32123771.7399999984},{"city":"Mumbai","net_gmv":29164027.4899999984},{"city":"Gurugram","net_gmv":17017372.6600000001},{"city":"Hyderabad","net_gmv":16815852.5199999996}]
```sql
SELECT city, SUM(gmv-refund) net_gmv FROM v_orders GROUP BY city ORDER BY net_gmv DESC;
```

## Q3
[{"night_share_pct":16.89}]
```sql
SELECT 100*AVG(night) night_share_pct FROM v_orders;
```

## Q4
[{"night":1,"aov":475.076},{"night":0,"aov":575.301}]
```sql
SELECT night, AVG(gmv) aov FROM v_orders GROUP BY night;
```

## Q5
[{"night":1,"on_time_pct":80.312},{"night":0,"on_time_pct":66.584}]
```sql
SELECT night, 100*AVG(delivered_minutes<=promised_minutes) on_time_pct FROM v_orders GROUP BY night;
```

## Q6
[{"night":1,"cm_per_order":-21.522,"cm_after_refunds":-34.438},{"night":0,"cm_per_order":97.174,"cm_after_refunds":86.759}]
```sql
SELECT night, AVG(cm) cm_per_order, AVG(cm-refund) cm_after_refunds FROM v_orders GROUP BY night;
```

## Q7
[{"city":"Hyderabad","cm":-52.143},{"city":"Gurugram","cm":-50.655},{"city":"Mumbai","cm":-9.408},{"city":"Bengaluru","cm":-1.769}]
```sql
SELECT city, AVG(cm) cm FROM v_orders WHERE night GROUP BY city ORDER BY cm;
```

## Q8
[{"repeat_pct":85.716}]
```sql
SELECT 100*AVG(c>=2) repeat_pct FROM (SELECT customer_id, COUNT(*) c FROM v_orders WHERE night GROUP BY customer_id) t;
```

## Q9
[{"night":1,"refund_pct":2.719},{"night":0,"refund_pct":1.81}]
```sql
SELECT night, 100*SUM(refund)/SUM(gmv) refund_pct FROM v_orders GROUP BY night;
```

## Q10
[{"duplicates":3702}]
```sql
SELECT COUNT(*)-COUNT(DISTINCT order_id) duplicates FROM orders_raw;
```

## Q11
[{"utc_rows":102224}]
```sql
SELECT COUNT(*) utc_rows FROM orders_raw WHERE created_at LIKE '%Z';
```

## Q12
[{"free_delivery":0.747,"control":0.65,"lift_pct":14.859}]
```sql
WITH g AS (SELECT e.experiment_group grp, COUNT(o.order_id)/COUNT(DISTINCT e.customer_id) per_user FROM experiment_assignment e LEFT JOIN v_orders o ON o.customer_id=e.customer_id AND o.night GROUP BY grp)
SELECT f.per_user free_delivery, c.per_user control, 100*(f.per_user/c.per_user-1) lift_pct FROM g f JOIN g c ON f.grp='free_delivery' AND c.grp='control';
```
