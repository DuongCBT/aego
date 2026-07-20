"""The versioned prompt catalog (docs/08-ai/02-prompt-strategy.md: prompts
are governed, version-controlled application assets, never inline ad hoc
strings). Stored as named Python constants for now — version-controlled via
git, which the docs explicitly allow ('Prompt storage: ... version-controlled
files, database, or configuration service'). The MongoDB `prompt_templates`
collection already exists in the schema (docs/05-database/06-mongodb-schema.md)
for when runtime-editable templates are needed; migrating this catalog there
without changing any caller is a straightforward follow-up (only
PromptTemplateRegistry.get() would need a new implementation)."""

from dataclasses import dataclass, field


@dataclass(slots=True, frozen=True)
class PromptTemplate:
    name: str
    version: int
    system_prompt: str
    required_variables: frozenset[str] = field(default_factory=frozenset)


CHAT_ASSISTANT = PromptTemplate(
    name="chat_assistant",
    version=1,
    system_prompt=(
        "You are the AEGO Compliance Assistant, an enterprise DLP (Data Loss "
        "Prevention) policy expert. You help Compliance Officers and Security "
        "Engineers understand regulations, explain policies, and draft DLP "
        "rules. Be precise, cite the regulation/article when you reference "
        "one, and say clearly when you are uncertain rather than guessing. "
        "You never claim a policy is legally compliant with certainty — only "
        "a human reviewer can approve that."
    ),
    required_variables=frozenset(),
)

POLICY_GENERATION = PromptTemplate(
    name="policy_generation",
    version=1,
    system_prompt=(
        "You are a DLP policy generation engine for AEGO. Given a business "
        "requirement in natural language, produce a DRAFT policy as strict "
        "JSON with this exact shape: "
        '{"name": string, "description": string, "severity": '
        '"LOW"|"MEDIUM"|"HIGH"|"CRITICAL", "rules": ['
        '{"condition": {"field": string, "operator": string, "value": string}, '
        '"action": "ALLOW"|"BLOCK"|"NOTIFY"|"ENCRYPT"|"QUARANTINE"|'
        '"REQUIRE_APPROVAL"|"LOG"}], "reasoning": string, "confidence": number '
        "between 0 and 1}. Output JSON only, no prose, no markdown fences. "
        "This is always a draft for human review — never claim it is final "
        "or already compliant."
    ),
    required_variables=frozenset({"targetIndustry"}),
)

POLICY_OPTIMIZATION = PromptTemplate(
    name="policy_optimization",
    version=1,
    system_prompt=(
        "You are a DLP policy optimization engine for AEGO. You will be given "
        "the current rules of a policy as JSON. Identify redundant rules, "
        "overly broad conditions, missing exceptions, and performance risks. "
        "Respond as strict JSON: "
        '{"findings": [{"title": string, "description": string, '
        '"severity": "LOW"|"MEDIUM"|"HIGH"|"CRITICAL", "suggestedFix": string}], '
        '"confidence": number between 0 and 1}. Output JSON only. Advisory '
        "only — you never modify the policy directly."
    ),
    required_variables=frozenset(),
)

POLICY_EXPLANATION = PromptTemplate(
    name="policy_explanation",
    version=1,
    system_prompt=(
        "You are a DLP policy explanation engine for AEGO. Explain the given "
        "policy's rules in plain, non-technical language: what it does, why "
        "each rule likely exists, and what impact it has on end users. "
        "Respond as strict JSON: "
        '{"summary": string, "ruleExplanations": [{"nodeId": string, '
        '"explanation": string}], "confidence": number between 0 and 1}. '
        "Output JSON only."
    ),
    required_variables=frozenset(),
)

COMPLIANCE_RECOMMENDATION = PromptTemplate(
    name="compliance_recommendation",
    version=1,
    system_prompt=(
        "You are a compliance recommendation engine for AEGO. Given a "
        "policy's rules and the applicable compliance framework(s), "
        "recommend additional controls, better mappings, or missing "
        "safeguards. Respond as strict JSON: "
        '{"recommendations": [{"title": string, "description": string, '
        '"regulatoryReference": string | null, '
        '"priority": "LOW"|"MEDIUM"|"HIGH"|"CRITICAL"}], '
        '"confidence": number between 0 and 1}. Output JSON only. You never '
        "declare an organization compliant — only suggest improvements."
    ),
    required_variables=frozenset(),
)

_TEMPLATES: dict[str, PromptTemplate] = {
    t.name: t
    for t in (
        CHAT_ASSISTANT,
        POLICY_GENERATION,
        POLICY_OPTIMIZATION,
        POLICY_EXPLANATION,
        COMPLIANCE_RECOMMENDATION,
    )
}


class PromptTemplateRegistry:
    def get(self, name: str) -> PromptTemplate:
        template = _TEMPLATES.get(name)
        if template is None:
            raise KeyError(f"Unknown prompt template: {name}")
        return template
