import pytest

from domain.exceptions.errors import PromptRenderError
from domain.services.prompt_composer import PromptContext, compose_prompt
from domain.services.prompt_templates import (
    CHAT_ASSISTANT,
    POLICY_GENERATION,
    PromptTemplate,
    PromptTemplateRegistry,
)


def test_compose_renders_variables_and_layers_context():
    context = PromptContext(
        workspace_name="Acme Corp",
        business_task="Generate Policy",
        compliance_frameworks=["PDPL_VN", "GDPR"],
    )
    composed = compose_prompt(
        POLICY_GENERATION, {"targetIndustry": "Banking"}, context, "Block SSNs in outbound email"
    )
    assert "Acme Corp" in composed.system_prompt
    assert "Generate Policy" in composed.system_prompt
    assert "PDPL_VN, GDPR" in composed.system_prompt
    assert composed.user_prompt == "Block SSNs in outbound email"
    assert composed.template_name == "policy_generation"
    assert composed.template_version == 1


def test_compose_omits_empty_optional_layers():
    context = PromptContext(workspace_name="Acme", business_task="Chat")
    composed = compose_prompt(CHAT_ASSISTANT, {}, context, "hello")
    assert "compliance framework" not in composed.system_prompt.lower()
    assert "relevant knowledge" not in composed.system_prompt.lower()


def test_compose_includes_knowledge_snippets_when_present():
    context = PromptContext(
        workspace_name="Acme", business_task="Explain", knowledge_snippets=["PDPL Article 18: ..."]
    )
    composed = compose_prompt(CHAT_ASSISTANT, {}, context, "explain this")
    assert "PDPL Article 18" in composed.system_prompt


def test_missing_required_variable_raises():
    context = PromptContext(workspace_name="Acme", business_task="Generate Policy")
    with pytest.raises(PromptRenderError):
        compose_prompt(POLICY_GENERATION, {}, context, "some requirement")


def test_variable_substitution_in_system_prompt_body():
    template = PromptTemplate(
        name="custom", version=1, system_prompt="Hello {{name}}, welcome to {{place}}.",
        required_variables=frozenset({"name", "place"}),
    )
    context = PromptContext(workspace_name="W", business_task="T")
    composed = compose_prompt(template, {"name": "Alice", "place": "AEGO"}, context, "hi")
    assert "Hello Alice, welcome to AEGO." in composed.system_prompt


def test_registry_lookup():
    registry = PromptTemplateRegistry()
    assert registry.get("chat_assistant").name == "chat_assistant"
    with pytest.raises(KeyError):
        registry.get("no-such-template")


def test_system_prompt_never_contains_output_instructions_before_layering():
    # Guards the documented ordering: template body first, output
    # instructions must be the LAST layer.
    context = PromptContext(workspace_name="W", business_task="T", output_format="JSON")
    composed = compose_prompt(POLICY_GENERATION, {"targetIndustry": "Retail"}, context, "req")
    assert composed.system_prompt.strip().endswith("Respond in JSON only, matching the schema above exactly.")
