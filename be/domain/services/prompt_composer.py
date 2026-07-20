"""Prompt Service core logic: renders a versioned PromptTemplate's
{{variables}} and layers it with request-specific context, following the
architecture in docs/08-ai/02-prompt-strategy.md:

    System Prompt -> Workspace Context -> Business Context ->
    Compliance Context -> Knowledge Context (RAG) -> User Prompt ->
    Output Instructions

The System Prompt itself never contains user-specific information (docs
constraint) — that only enters via the layers appended after it. Knowledge
Context is deliberately optional/empty here: RAG retrieval is out of scope
for this module and can populate `knowledge_snippets` later without any
change to this function's signature.
"""

import re
from dataclasses import dataclass, field

from domain.exceptions.errors import PromptRenderError
from domain.services.prompt_templates import PromptTemplate

_VARIABLE_PATTERN = re.compile(r"\{\{(\w+)\}\}")


@dataclass(slots=True, frozen=True)
class PromptContext:
    workspace_name: str
    business_task: str
    compliance_frameworks: list[str] = field(default_factory=list)
    knowledge_snippets: list[str] = field(default_factory=list)
    output_format: str = "JSON"


@dataclass(slots=True, frozen=True)
class ComposedPrompt:
    system_prompt: str
    user_prompt: str
    template_name: str
    template_version: int


def render_variables(text: str, variables: dict[str, str]) -> str:
    def _substitute(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            raise PromptRenderError(f"Missing prompt variable: {{{{{key}}}}}")
        return variables[key]

    return _VARIABLE_PATTERN.sub(_substitute, text)


def compose_prompt(
    template: PromptTemplate,
    variables: dict[str, str],
    context: PromptContext,
    user_request: str,
) -> ComposedPrompt:
    missing = template.required_variables - variables.keys()
    if missing:
        raise PromptRenderError(f"Missing required prompt variables: {sorted(missing)}")

    rendered_template = render_variables(template.system_prompt, variables)

    layers = [
        rendered_template,
        f"Workspace: {context.workspace_name}",
        f"Task: {context.business_task}",
    ]
    if context.compliance_frameworks:
        layers.append(f"Applicable compliance frameworks: {', '.join(context.compliance_frameworks)}")
    if context.knowledge_snippets:
        layers.append("Relevant knowledge:\n" + "\n---\n".join(context.knowledge_snippets))
    layers.append(f"Respond in {context.output_format} only, matching the schema above exactly.")

    return ComposedPrompt(
        system_prompt="\n\n".join(layers),
        user_prompt=user_request,
        template_name=template.name,
        template_version=template.version,
    )
