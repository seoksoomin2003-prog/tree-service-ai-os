CREATE TABLE image_metadata (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenants(id),
    user_id UUID REFERENCES users(id),
    file_name VARCHAR NOT NULL,
    file_type VARCHAR NOT NULL,
    file_size NUMERIC NOT NULL,
    bucket_path VARCHAR NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- RLS policies for tenant isolation
ALTER TABLE image_metadata ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Tenant isolation for image_metadata" ON image_metadata
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
