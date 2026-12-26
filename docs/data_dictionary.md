# Columns
- orders: order_id (key), customer_id, store_id, rider_id (keys to dimensions), city, created_at, source_system (app = IST, legacy_pos = UTC), status, gmv, discount, delivery_fee, promo_code, promised_minutes, delivered_minutes, is_test
- customers: customer_id, city, signup_date
- stores: store_id, city, night_enabled
- riders: rider_id, city
- experiment_assignment: customer_id, experiment_group, assigned_at
- cost_rider_by_hour: hour, rider_cost_per_order
