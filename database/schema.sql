CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), email STRING(320) NOT NULL UNIQUE,
  full_name STRING(200), created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS assets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  asset_type STRING(100) NOT NULL, brand STRING(120) NOT NULL, model STRING(160) NOT NULL, serial_number STRING(200),
  purchase_date DATE, warranty_end_date DATE, purchase_price DECIMAL(14,2), currency STRING(3) NOT NULL DEFAULT 'USD',
  location_name STRING(200), notes STRING, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  INDEX ix_assets_user_id (user_id)
);
CREATE TABLE IF NOT EXISTS documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  asset_id UUID REFERENCES assets(id) ON DELETE SET NULL, document_type STRING(80) NOT NULL, file_name STRING(255) NOT NULL,
  s3_key STRING(1024), extracted_text STRING, extraction_status STRING(40) NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), INDEX ix_documents_asset_id (asset_id)
);
CREATE TABLE IF NOT EXISTS incidents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), asset_id UUID NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
  title STRING(200) NOT NULL, description STRING, category STRING(80) NOT NULL DEFAULT 'other', severity STRING(30) NOT NULL DEFAULT 'medium',
  status STRING(40) NOT NULL DEFAULT 'open', diagnosis_summary STRING, resolution_summary STRING, resolved BOOL NOT NULL DEFAULT false,
  resolved_at TIMESTAMPTZ, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  INDEX ix_incidents_asset_created (asset_id, created_at DESC)
);
CREATE TABLE IF NOT EXISTS repair_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), incident_id UUID NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
  event_type STRING(80) NOT NULL, description STRING, provider_name STRING(200), cost DECIMAL(14,2), currency STRING(3) NOT NULL DEFAULT 'USD',
  part_replaced STRING(200), successful BOOL, created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS agent_actions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
  action_name STRING(120) NOT NULL, input_data JSONB NOT NULL DEFAULT '{}', output_data JSONB NOT NULL DEFAULT '{}',
  approval_status STRING(40) NOT NULL DEFAULT 'not_required', executed_by STRING(80) NOT NULL DEFAULT 'system', created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS memories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  asset_id UUID REFERENCES assets(id) ON DELETE SET NULL, incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
  memory_type STRING(80) NOT NULL, title STRING(200) NOT NULL, content STRING NOT NULL, source_type STRING(80) NOT NULL, source_id UUID,
  metadata JSONB NOT NULL DEFAULT '{}', importance_score DECIMAL(5,4) NOT NULL DEFAULT 0.5000,
  outcome_score DECIMAL(5,4), confidence DECIMAL(5,4) NOT NULL DEFAULT 0.5000, embedding VECTOR(1536),
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(), created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  INDEX ix_memories_asset_type (asset_id, memory_type),
  INDEX ix_memories_asset_timeline (asset_id, occurred_at),
  INDEX ix_memories_user_created (user_id, created_at)
);
