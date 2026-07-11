-- Demo-only identity until authentication is implemented.
UPSERT INTO users (id, email, full_name)
VALUES ('00000000-0000-4000-8000-000000000001', 'demo@fixrecall.local', 'Demo User');

UPSERT INTO assets (id, user_id, asset_type, brand, model, serial_number, purchase_date, warranty_end_date, currency, location_name)
VALUES ('00000000-0000-4000-8000-000000000010', '00000000-0000-4000-8000-000000000001', 'Laptop', 'Framework', 'Laptop 13', 'DEMO-001', '2025-03-12', '2027-03-12', 'USD', 'Home office');
