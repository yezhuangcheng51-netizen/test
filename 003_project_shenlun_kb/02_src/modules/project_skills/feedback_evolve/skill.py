"""Human-approved prompt and taxonomy evolution proposals."""

from __future__ import annotations

from collections import Counter

from shenlun_harness.store import MemoryStore


class FeedbackEvolveSkill:
    def __init__(self, store: MemoryStore):
        self.store = store

    def dry_run(self) -> dict:
        feedback = self.store.list_feedback()
        actions = Counter(item["action"] for item in feedback)
        reasons = Counter(item["reason"] or "" for item in feedback)
        payload = {
            "feedback_count": len(feedback),
            "actions": dict(actions),
            "top_reasons": [reason for reason, _ in reasons.most_common(5) if reason],
            "suggestions": self._suggestions(actions, reasons),
        }
        proposal_id = self.store.create_proposal(payload)
        proposal = self.store.get_proposal(proposal_id)
        return {"id": proposal_id, "status": proposal["status"], "payload": proposal["payload"]}

    def approve(self, proposal_id: str) -> dict:
        proposal = self.store.approve_proposal(proposal_id)
        return {"id": proposal_id, "status": proposal["status"], "payload": proposal["payload"]}

    @staticmethod
    def _suggestions(actions: Counter, reasons: Counter) -> list[str]:
        suggestions = []
        if actions.get("reject", 0) > 0:
            suggestions.append("复查被拒绝素材对应的抽取提示词和主题标签边界。")
        if any("标签" in reason for reason in reasons):
            suggestions.append("生成待人工审核的主题标签合并建议。")
        return suggestions or ["当前反馈不足，暂不建议修改正式规则。"]
