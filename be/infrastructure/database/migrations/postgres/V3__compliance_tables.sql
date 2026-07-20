-- V3__compliance_tables.sql
-- Compliance domain: Regulation -> Requirement (article) -> Control -> mapping
-- to policy versions, plus assessments and gaps.
-- Source of truth: docs/03-domain/03-compliance-domain.md, docs/05-database/01-erd.md

-- ---------------------------------------------------------------------------
-- compliance_frameworks (regulations: PDPL, GDPR, ISO 27001, NIST, ...)
-- Read-only for end users; maintained via seed/admin tooling.
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_frameworks (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code           VARCHAR(64) NOT NULL UNIQUE,
    name           VARCHAR(255) NOT NULL,
    country        VARCHAR(64),
    version        VARCHAR(64),
    effective_date DATE,
    description    TEXT,
    source_url     TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_frameworks_updated_at
    BEFORE UPDATE ON compliance_frameworks FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_articles (regulation requirements, e.g. "PDPL Article 18")
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_articles (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    framework_id   UUID NOT NULL REFERENCES compliance_frameworks (id),
    article_number VARCHAR(64) NOT NULL,
    title          VARCHAR(512) NOT NULL,
    description    TEXT,
    priority       VARCHAR(16)
                   CONSTRAINT ck_compliance_articles_priority
                   CHECK (priority IS NULL OR priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    category       VARCHAR(128),
    keywords       TEXT[] NOT NULL DEFAULT '{}',
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_compliance_articles_framework_number UNIQUE (framework_id, article_number)
);

CREATE TRIGGER trg_compliance_articles_updated_at
    BEFORE UPDATE ON compliance_articles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_controls (technical controls satisfying one or more articles)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_controls (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id          UUID NOT NULL REFERENCES compliance_articles (id),
    name                VARCHAR(255) NOT NULL,
    category            VARCHAR(16) NOT NULL
                        CONSTRAINT ck_compliance_controls_category
                        CHECK (category IN ('PREVENTIVE', 'DETECTIVE', 'CORRECTIVE', 'COMPENSATING')),
    severity            VARCHAR(16)
                        CONSTRAINT ck_compliance_controls_severity
                        CHECK (severity IS NULL OR severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    implementation_type VARCHAR(64),
    description         TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_controls_updated_at
    BEFORE UPDATE ON compliance_controls FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- policy_compliance (N:M resolver: which version satisfies which article).
-- Re-analysis appends a new row rather than mutating history, so there is
-- deliberately NO unique constraint on (policy_version_id, compliance_article_id).
-- ---------------------------------------------------------------------------
CREATE TABLE policy_compliance (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_version_id     UUID NOT NULL REFERENCES policy_versions (id),
    compliance_article_id UUID NOT NULL REFERENCES compliance_articles (id),
    status                VARCHAR(32) NOT NULL
                          CONSTRAINT ck_policy_compliance_status
                          CHECK (status IN ('COMPLIANT', 'PARTIALLY_COMPLIANT', 'NON_COMPLIANT', 'NOT_APPLICABLE')),
    confidence            NUMERIC(4, 3)
                          CONSTRAINT ck_policy_compliance_confidence
                          CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    recommendation        TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by            UUID REFERENCES users (id)
);

-- ---------------------------------------------------------------------------
-- compliance_assessments (point-in-time evaluation of a workspace vs a framework)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_assessments (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id),
    framework_id    UUID NOT NULL REFERENCES compliance_frameworks (id),
    assessment_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    assessment_type VARCHAR(16) NOT NULL DEFAULT 'AUTOMATIC'
                    CONSTRAINT ck_compliance_assessments_type
                    CHECK (assessment_type IN ('AUTOMATIC', 'MANUAL', 'HYBRID')),
    score           NUMERIC(5, 2)
                    CONSTRAINT ck_compliance_assessments_score
                    CHECK (score IS NULL OR (score >= 0 AND score <= 100)),
    status          VARCHAR(32) NOT NULL DEFAULT 'RUNNING'
                    CONSTRAINT ck_compliance_assessments_status
                    CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by      UUID REFERENCES users (id)
);

CREATE TRIGGER trg_compliance_assessments_updated_at
    BEFORE UPDATE ON compliance_assessments FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- compliance_gaps (missing controls/policies found by an assessment)
-- ---------------------------------------------------------------------------
CREATE TABLE compliance_gaps (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES compliance_assessments (id),
    article_id    UUID NOT NULL REFERENCES compliance_articles (id),
    severity      VARCHAR(16) NOT NULL
                  CONSTRAINT ck_compliance_gaps_severity
                  CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    description   TEXT NOT NULL,
    status        VARCHAR(16) NOT NULL DEFAULT 'OPEN'
                  CONSTRAINT ck_compliance_gaps_status
                  CHECK (status IN ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'ACCEPTED')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_compliance_gaps_updated_at
    BEFORE UPDATE ON compliance_gaps FOR EACH ROW EXECUTE FUNCTION set_updated_at();
