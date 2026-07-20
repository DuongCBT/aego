-- V7__seed_reference_data.sql
-- Reference/seed data only (docs/05-database/05-migrations.md: roles,
-- permissions, compliance frameworks, default workspace - never business data).
-- Idempotent: every statement is ON CONFLICT DO NOTHING.
--
-- NOTE: no user is seeded. Passwords are Argon2id-hashed at the application
-- layer; create the first administrator with the bootstrap script (follow-up),
-- never by inserting a hash literal here.

-- ---------------------------------------------------------------------------
-- Built-in roles (docs/07-security/02-rbac.md §5; is_system = cannot be deleted)
-- ---------------------------------------------------------------------------
INSERT INTO roles (name, description, is_system) VALUES
    ('System Administrator',       'Manage platform, organizations, and system settings', TRUE),
    ('Organization Administrator', 'Manage organization settings, users, and roles',       TRUE),
    ('Compliance Officer',         'Create policies, manage templates, submit for review', TRUE),
    ('Security Engineer',          'Design DLP rules, use Policy Builder, test policies',  TRUE),
    ('Reviewer',                   'Review, approve, or reject policies',                  TRUE),
    ('Auditor',                    'View audit logs and policy history, export reports',   TRUE),
    ('Viewer',                     'Read-only access',                                     TRUE)
ON CONFLICT (name) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Permission catalog (docs/07-security/02-rbac.md §7-§16, dot notation).
-- Must stay in sync with be/domain/value_objects/permissions.py.
-- ---------------------------------------------------------------------------
INSERT INTO permissions (code, description) VALUES
    ('policy.read',                  'View policies'),
    ('policy.create',                'Create policies'),
    ('policy.update',                'Edit draft policies'),
    ('policy.delete',                'Soft delete draft policies'),
    ('policy.activate',              'Activate approved policies'),
    ('policy.archive',               'Archive policies'),
    ('policy.export',                'Export policies'),
    ('version.read',                 'View versions'),
    ('version.compare',              'Compare versions'),
    ('version.restore',              'Restore historical version'),
    ('version.publish',              'Publish draft version'),
    ('builder.read',                 'View Builder'),
    ('builder.edit',                 'Edit Builder'),
    ('builder.validate',             'Validate graph'),
    ('builder.publish',              'Submit Builder changes'),
    ('builder.import',               'Import Builder'),
    ('builder.export',               'Export Builder'),
    ('approval.read',                'View approval requests'),
    ('approval.submit',              'Submit for review'),
    ('approval.approve',             'Approve policy'),
    ('approval.reject',              'Reject policy'),
    ('compliance.read',              'View compliance information'),
    ('compliance.template.apply',    'Apply templates'),
    ('compliance.assessment.create', 'Create assessments'),
    ('compliance.assessment.read',   'View assessments'),
    ('compliance.gap.analyze',       'Perform gap analysis'),
    ('ai.chat',                      'Chat with AI'),
    ('ai.generate',                  'Generate policies'),
    ('ai.improve',                   'Improve policy'),
    ('ai.explain',                   'Explain regulations'),
    ('ai.gap',                       'AI gap analysis'),
    ('audit.read',                   'View audit logs'),
    ('audit.export',                 'Export audit logs'),
    ('user.read',                    'View users'),
    ('user.create',                  'Create users'),
    ('user.update',                  'Update users'),
    ('user.disable',                 'Disable users'),
    ('user.delete',                  'Delete users'),
    ('organization.read',            'View organization'),
    ('organization.update',          'Update organization'),
    ('organization.settings',        'Manage settings'),
    ('system.settings',              'Manage system settings'),
    ('system.logs',                  'View system logs'),
    ('system.metrics',               'View system metrics'),
    ('system.organization.manage',   'Manage organizations'),
    ('system.role.manage',           'Manage roles')
ON CONFLICT (code) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Role-permission matrix (docs/07-security/02-rbac.md §17 rows as given;
-- remaining cells extrapolated from the §5 role responsibilities).
-- ---------------------------------------------------------------------------

-- System Administrator: every permission.
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r CROSS JOIN permissions p
WHERE r.name = 'System Administrator'
ON CONFLICT DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM (VALUES
    -- Organization Administrator
    ('Organization Administrator', 'policy.read'),
    ('Organization Administrator', 'policy.create'),
    ('Organization Administrator', 'policy.update'),
    ('Organization Administrator', 'policy.delete'),
    ('Organization Administrator', 'policy.activate'),
    ('Organization Administrator', 'policy.archive'),
    ('Organization Administrator', 'policy.export'),
    ('Organization Administrator', 'version.read'),
    ('Organization Administrator', 'version.compare'),
    ('Organization Administrator', 'version.restore'),
    ('Organization Administrator', 'builder.read'),
    ('Organization Administrator', 'approval.read'),
    ('Organization Administrator', 'compliance.read'),
    ('Organization Administrator', 'compliance.assessment.read'),
    ('Organization Administrator', 'ai.chat'),
    ('Organization Administrator', 'audit.read'),
    ('Organization Administrator', 'audit.export'),
    ('Organization Administrator', 'user.read'),
    ('Organization Administrator', 'user.create'),
    ('Organization Administrator', 'user.update'),
    ('Organization Administrator', 'user.disable'),
    ('Organization Administrator', 'user.delete'),
    ('Organization Administrator', 'organization.read'),
    ('Organization Administrator', 'organization.update'),
    ('Organization Administrator', 'organization.settings'),
    -- Compliance Officer
    ('Compliance Officer', 'policy.read'),
    ('Compliance Officer', 'policy.create'),
    ('Compliance Officer', 'policy.update'),
    ('Compliance Officer', 'policy.delete'),
    ('Compliance Officer', 'policy.export'),
    ('Compliance Officer', 'version.read'),
    ('Compliance Officer', 'version.compare'),
    ('Compliance Officer', 'version.restore'),
    ('Compliance Officer', 'builder.read'),
    ('Compliance Officer', 'builder.export'),
    ('Compliance Officer', 'approval.read'),
    ('Compliance Officer', 'approval.submit'),
    ('Compliance Officer', 'compliance.read'),
    ('Compliance Officer', 'compliance.template.apply'),
    ('Compliance Officer', 'compliance.assessment.create'),
    ('Compliance Officer', 'compliance.assessment.read'),
    ('Compliance Officer', 'compliance.gap.analyze'),
    ('Compliance Officer', 'ai.chat'),
    ('Compliance Officer', 'ai.generate'),
    ('Compliance Officer', 'ai.improve'),
    ('Compliance Officer', 'ai.explain'),
    ('Compliance Officer', 'ai.gap'),
    -- Security Engineer
    ('Security Engineer', 'policy.read'),
    ('Security Engineer', 'policy.create'),
    ('Security Engineer', 'policy.update'),
    ('Security Engineer', 'policy.delete'),
    ('Security Engineer', 'policy.export'),
    ('Security Engineer', 'version.read'),
    ('Security Engineer', 'version.compare'),
    ('Security Engineer', 'version.restore'),
    ('Security Engineer', 'builder.read'),
    ('Security Engineer', 'builder.edit'),
    ('Security Engineer', 'builder.validate'),
    ('Security Engineer', 'builder.publish'),
    ('Security Engineer', 'builder.import'),
    ('Security Engineer', 'builder.export'),
    ('Security Engineer', 'approval.read'),
    ('Security Engineer', 'approval.submit'),
    ('Security Engineer', 'compliance.read'),
    ('Security Engineer', 'compliance.assessment.read'),
    ('Security Engineer', 'ai.chat'),
    ('Security Engineer', 'ai.generate'),
    ('Security Engineer', 'ai.improve'),
    ('Security Engineer', 'ai.explain'),
    ('Security Engineer', 'ai.gap'),
    -- Reviewer
    ('Reviewer', 'policy.read'),
    ('Reviewer', 'policy.activate'),
    ('Reviewer', 'version.read'),
    ('Reviewer', 'version.compare'),
    ('Reviewer', 'version.publish'),
    ('Reviewer', 'builder.read'),
    ('Reviewer', 'approval.read'),
    ('Reviewer', 'approval.approve'),
    ('Reviewer', 'approval.reject'),
    ('Reviewer', 'compliance.read'),
    ('Reviewer', 'compliance.assessment.read'),
    ('Reviewer', 'ai.chat'),
    ('Reviewer', 'ai.explain'),
    -- Auditor
    ('Auditor', 'policy.read'),
    ('Auditor', 'policy.export'),
    ('Auditor', 'version.read'),
    ('Auditor', 'version.compare'),
    ('Auditor', 'builder.read'),
    ('Auditor', 'compliance.read'),
    ('Auditor', 'compliance.assessment.read'),
    ('Auditor', 'audit.read'),
    ('Auditor', 'audit.export'),
    -- Viewer
    ('Viewer', 'policy.read'),
    ('Viewer', 'version.read'),
    ('Viewer', 'builder.read'),
    ('Viewer', 'compliance.read')
) AS m (role_name, permission_code)
JOIN roles r ON r.name = m.role_name
JOIN permissions p ON p.code = m.permission_code
ON CONFLICT DO NOTHING;

-- ---------------------------------------------------------------------------
-- Compliance frameworks (docs/03-domain/03-compliance-domain.md + README)
-- ---------------------------------------------------------------------------
INSERT INTO compliance_frameworks (code, name, country, version, effective_date, description) VALUES
    ('PDPL_VN',  'Vietnam Personal Data Protection (Nghị định 13/2023/NĐ-CP)', 'VN', '13/2023', DATE '2023-07-01',
     'Vietnam decree on personal data protection'),
    ('GDPR',     'General Data Protection Regulation',                          'EU', '2016/679', DATE '2018-05-25',
     'EU regulation on data protection and privacy'),
    ('ISO_27001','ISO/IEC 27001 Information Security Management',              NULL, '2022',     DATE '2022-10-25',
     'International standard for information security management systems'),
    ('NIST_CSF', 'NIST Cybersecurity Framework',                                'US', '2.0',      DATE '2024-02-26',
     'US framework for managing cybersecurity risk'),
    ('PCI_DSS',  'Payment Card Industry Data Security Standard',                NULL, '4.0',      DATE '2022-03-31',
     'Security standard for organizations handling card data'),
    ('HIPAA',    'Health Insurance Portability and Accountability Act',         'US', '1996',     DATE '2003-04-14',
     'US regulation for protected health information')
ON CONFLICT (code) DO NOTHING;

-- ---------------------------------------------------------------------------
-- Default workspace
-- ---------------------------------------------------------------------------
INSERT INTO workspaces (name, description, status)
VALUES ('Default Workspace', 'Initial workspace created by seed migration', 'ACTIVE')
ON CONFLICT (name) WHERE deleted_at IS NULL DO NOTHING;
