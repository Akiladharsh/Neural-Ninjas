from app.domain.models.obligation import Obligation


class ActionDrafterAgent:
    def draft(self, obligation: Obligation, original_policy_text: str | None) -> dict[str, str]:
        policy_text = original_policy_text or "No corresponding policy text was identified."
        proposed = (
            f"{policy_text}\n\nProposed addition (requires Compliance approval): "
            f"{obligation.action_required}"
        )
        task = f"{obligation.action_required} Owner: {obligation.responsible_party}."
        return {"original_policy_text": policy_text, "proposed_policy_text": proposed, "task": task}
