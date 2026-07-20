-- V9__compliance_templates_and_evidence.sql
-- Compliance Template (+ its rules and covered-requirement mapping) and
-- Compliance Evidence, both documented in docs/03-domain/03-compliance-domain.md
-- (§8, §12) and docs/06-api/06-compliance-api.md (§10-12, §19-20) but not
-- yet present after V3__compliance_tables.sql.

-- ---------------------------------------------------------------------------
-- compliance_templates (reusable implementation blueprint; immutable once
-- PUBLISHED per docs/03-domain/03-compliance-domain.md §8)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_templates (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(255) NOT NULL,
    version     INTEGER NOT NULL DEFAULT 1,
    status      VARCHAR(16) NOT NULL DEFAULT 'DRAFT'
                CONSTRAINT ck_compliance_templates_status
                CHECK (status IN ('DRAFT', 'PUBLISHED', 'ARCHIVED')),
    industry    VARCHAR(128),
    description TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by  UUID REFERENCES users (id),
    updated_by  UUID REFERENCES users (id)
);

CREATE TRIGGER trg_compliance_templates_updated_at
    BEFORE UPDATE ON compliance_templates FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_template_articles ("Covered Requirements": which articles this
-- template's controls implement — docs/06-api/06-compliance-api.md §11)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_template_articles (
    template_id UUID NOT NULL REFERENCES compliance_templates (id),
    article_id  UUID NOT NULL REFERENCES compliance_articles (id),
    PRIMARY KEY (template_id, article_id)
);

-- ---------------------------------------------------------------------------
-- compliance_template_rules (Template -> Policy Rules -> Conditions -> Actions,
-- docs/03-domain/03-compliance-domain.md §8). Deliberately reuses the same
-- condition/action vocabulary as the Builder/Rule Engine modules
-- (domain/value_objects/builder.py) rather than inventing a parallel one, so
-- "Apply Template" can compile each row straight into a Builder graph node.
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_template_rules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id     UUID NOT NULL REFERENCES compliance_templates (id),
    name            VARCHAR(255) NOT NULL,
    field           VARCHAR(128) NOT NULL,
    operator        VARCHAR(32) NOT NULL,
    value           TEXT NOT NULL,
    data_type       VARCHAR(32) NOT NULL,
    action_kind     VARCHAR(32) NOT NULL,
    action_config   JSONB NOT NULL DEFAULT '{}'::jsonb,
    priority        INTEGER NOT NULL DEFAULT 100,
    display_order   INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_compliance_template_rules_template ON compliance_template_rules (template_id);

-- ---------------------------------------------------------------------------
-- compliance_evidence (proof of compliance; immutable after submission —
-- docs/03-domain/03-compliance-domain.md §12, docs/06-api/06-compliance-api.md §30)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_evidence (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id  UUID NOT NULL REFERENCES workspaces (id),
    assessment_id UUID REFERENCES compliance_assessments (id),
    evidence_type VARCHAR(16) NOT NULL
                  CONSTRAINT ck_compliance_evidence_type
                  CHECK (evidence_type IN ('AUTOMATIC', 'MANUAL')),
    title         VARCHAR(255) NOT NULL,
    description   TEXT,
    file_name     VARCHAR(255),
    content_type  VARCHAR(128),
    size_bytes    BIGINT,
    storage_path  TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by    UUID REFERENCES users (id),
    deleted_at    TIMESTAMPTZ,
    deleted_by    UUID REFERENCES users (id)
);

CREATE INDEX idx_compliance_evidence_workspace ON compliance_evidence (workspace_id);
CREATE INDEX idx_compliance_evidence_assessment ON compliance_evidence (assessment_id);
