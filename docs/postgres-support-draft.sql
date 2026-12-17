-- DESIGN DRAFT ONLY. Not executed or certified. Synthetic support data only.
-- Requires independent RLS and identity integration review before deployment.
BEGIN;
CREATE TABLE support_organizations (
    id text PRIMARY KEY
);
CREATE TABLE support_members (
    id uuid PRIMARY KEY,
    org text NOT NULL REFERENCES support_organizations(id),
    role text NOT NULL CHECK (role IN ('admin','agent','viewer')),
    UNIQUE(org,id)
);
CREATE TABLE support_tickets (
    id uuid PRIMARY KEY,
    org text NOT NULL REFERENCES support_organizations(id),
    owner uuid NOT NULL,
    category text NOT NULL CHECK (category IN ('restoration','payment_dispute','permanent_release')),
    status text NOT NULL CHECK (status IN ('OPEN','IN_REVIEW','SIMULATED_RESOLVED')),
    FOREIGN KEY(org,owner) REFERENCES support_members(org,id),
    UNIQUE(org,id)
);
CREATE TABLE support_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org text NOT NULL,
    ticket uuid NOT NULL,
    status text NOT NULL CHECK (status IN ('OPEN','IN_REVIEW','SIMULATED_RESOLVED')),
    FOREIGN KEY(org,ticket) REFERENCES support_tickets(org,id) ON DELETE CASCADE
);
CREATE INDEX support_tickets_org_idx ON support_tickets(org,id);
-- Default-deny for non-owner roles until reviewed identity policies are installed.
ALTER TABLE support_organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_tickets ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_organizations FORCE ROW LEVEL SECURITY;
ALTER TABLE support_members FORCE ROW LEVEL SECURITY;
ALTER TABLE support_tickets FORCE ROW LEVEL SECURITY;
ALTER TABLE support_history FORCE ROW LEVEL SECURITY;
COMMIT;
