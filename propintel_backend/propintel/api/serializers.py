"""
api/serializers.py

Input validation for the unified /api/v1/process/ endpoint.

The serializer enforces the standard request envelope and returns clean,
typed data to the view.  All business-logic validation lives in the
service layer — here we only validate structure and types.
"""
from rest_framework import serializers


class ProcessRequestSerializer(serializers.Serializer):
    """
    Validates the standard PropIntel request body:

        {
            "module":  "scraper",
            "action":  "fetch_712",
            "params":  { ... }          ← optional, defaults to {}
        }
    """
    module = serializers.CharField(
        max_length=64,
        help_text="Target module (e.g. 'scraper', 'risk_engine', 'ai').",
    )
    action = serializers.CharField(
        max_length=128,
        help_text="Action to perform within the module (e.g. 'fetch_712').",
    )
    params = serializers.DictField(
        child=serializers.JSONField(),
        required=False,
        default=dict,
        help_text="Arbitrary key-value parameters passed to the handler.",
    )

    def validate_module(self, value: str) -> str:
        return value.strip().lower()

    def validate_action(self, value: str) -> str:
        return value.strip().lower()
