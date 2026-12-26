-- Read-only user for the dashboard and the Ask the Data page.
-- On TiDB Cloud the user name must carry the cluster prefix, e.g. 24PbgjCcaw1DCjF.ai_ro.
CREATE OR REPLACE VIEW v_ai AS SELECT v.city, v.store_id, v.ts, v.hr, v.night, FLOOR(DATEDIFF(v.ts,'2026-09-28')/7)+1 week, a.experiment_group grp, v.gmv, v.refund, v.revenue, v.rider_cost, v.store_cost, v.cm, v.delivered_minutes<=v.promised_minutes on_time FROM v_orders v JOIN experiment_assignment a USING(customer_id);
CREATE USER IF NOT EXISTS 'ai_ro'@'%' IDENTIFIED BY 'change_me';
GRANT SELECT ON zippto_night_owl.v_orders TO 'ai_ro'@'%';
GRANT SELECT ON zippto_night_owl.v_ai TO 'ai_ro'@'%';
GRANT SELECT ON zippto_night_owl.experiment_assignment TO 'ai_ro'@'%';
GRANT SELECT ON zippto_night_owl.stores TO 'ai_ro'@'%';
GRANT SELECT ON zippto_night_owl.customers TO 'ai_ro'@'%';
