-- DESIGN DRAFT ONLY, synthetic support/payment records, no live gateway or device management.
-- Apply after postgres-support-draft.sql in a disposable database only, after review.
BEGIN;
ALTER TABLE support_tickets ADD CONSTRAINT support_ticket_owner_category_unique UNIQUE(org,id,owner,category);
CREATE TABLE support_payment_fixtures (
 id uuid PRIMARY KEY,
 org text NOT NULL REFERENCES support_organizations(id),
 owner uuid NOT NULL,
 reference text NOT NULL CHECK(reference ~ '^LAB-PAY-[A-Z0-9]{1,24}$'),
 amount_paise integer NOT NULL CHECK(amount_paise BETWEEN 1 AND 10000000),
 status text NOT NULL CHECK(status IN ('REPORTED','SIMULATED_MATCHED','NEEDS_REVIEW')),
 FOREIGN KEY(org,owner) REFERENCES support_members(org,id),
 UNIQUE(org,reference), UNIQUE(org,id), UNIQUE(org,id,owner)
);
CREATE TABLE support_payment_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 org text NOT NULL,
 payment uuid NOT NULL,
 actor uuid NOT NULL,
 event text NOT NULL CHECK(event IN ('REPORTED','SUPPORT_REQUEST:restoration','SUPPORT_REQUEST:payment_dispute','SIMULATED_MATCHED:matching_demo_receipt','NEEDS_REVIEW:matching_demo_receipt','NEEDS_REVIEW:missing_demo_receipt','NEEDS_REVIEW:reversed_demo_receipt')),
 recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(org,payment) REFERENCES support_payment_fixtures(org,id) ON DELETE CASCADE,
 FOREIGN KEY(org,actor) REFERENCES support_members(org,id)
);
CREATE TABLE support_payment_links (
 org text NOT NULL, payment uuid NOT NULL, owner uuid NOT NULL, ticket uuid NOT NULL UNIQUE,
 category text NOT NULL CHECK(category IN ('restoration','payment_dispute')),
 PRIMARY KEY(payment,category),
 FOREIGN KEY(org,payment,owner) REFERENCES support_payment_fixtures(org,id,owner) ON DELETE CASCADE,
 FOREIGN KEY(org,ticket,owner,category) REFERENCES support_tickets(org,id,owner,category) ON DELETE CASCADE
);
ALTER TABLE support_payment_fixtures ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_payment_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_payment_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_payment_fixtures FORCE ROW LEVEL SECURITY;
ALTER TABLE support_payment_history FORCE ROW LEVEL SECURITY;
ALTER TABLE support_payment_links FORCE ROW LEVEL SECURITY;
-- No runtime grants or permissive policies: identity integration and tenant policy tests pending.
COMMIT;
