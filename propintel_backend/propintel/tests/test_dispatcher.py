"""
tests/test_dispatcher.py

Unit tests for the dispatcher (router/dispatcher.py).

These tests do NOT require a running Django instance — they test the
registry and routing logic in isolation.
"""
import pytest
from core.exceptions import ModuleNotFoundError, ActionNotFoundError
from router.dispatcher import Dispatcher   # fresh instance per test


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def d():
    """Return a fresh Dispatcher instance (not the singleton)."""
    return Dispatcher()


# ─── Registration ─────────────────────────────────────────────────────────────

class TestRegistration:
    def test_register_via_decorator(self, d):
        @d.register("test_mod", "my_action")
        def handler(params):
            return {"ok": True}

        assert "test_mod" in d.list_modules()
        assert "my_action" in d.list_actions("test_mod")

    def test_register_bulk(self, d):
        d.register_bulk("bulk_mod", {
            "action_a": lambda p: {"a": 1},
            "action_b": lambda p: {"b": 2},
        })
        assert set(d.list_actions("bulk_mod")) == {"action_a", "action_b"}

    def test_describe_returns_full_map(self, d):
        d.register_bulk("mod_x", {"act_1": lambda p: {}, "act_2": lambda p: {}})
        desc = d.describe()
        assert "mod_x" in desc
        assert sorted(desc["mod_x"]) == ["act_1", "act_2"]


# ─── Dispatch ─────────────────────────────────────────────────────────────────

class TestDispatch:
    def test_dispatch_calls_handler(self, d):
        @d.register("math", "double")
        def double(params):
            return {"result": params["n"] * 2}

        result = d.dispatch(module="math", action="double", params={"n": 5})
        assert result == {"result": 10}

    def test_dispatch_passes_params(self, d):
        received = {}

        @d.register("echo", "ping")
        def echo(params):
            received.update(params)
            return {}

        d.dispatch(module="echo", action="ping", params={"key": "value"})
        assert received["key"] == "value"

    def test_dispatch_unknown_module_raises(self, d):
        with pytest.raises(ModuleNotFoundError):
            d.dispatch(module="nonexistent", action="anything", params={})

    def test_dispatch_unknown_action_raises(self, d):
        d.register_bulk("known_mod", {"real_action": lambda p: {}})
        with pytest.raises(ActionNotFoundError):
            d.dispatch(module="known_mod", action="ghost_action", params={})

    def test_handler_exception_propagates(self, d):
        @d.register("bad", "boom")
        def boom(params):
            raise ValueError("intentional boom")

        with pytest.raises(ValueError, match="intentional boom"):
            d.dispatch(module="bad", action="boom", params={})

    def test_multiple_modules_isolated(self, d):
        d.register_bulk("mod_a", {"act": lambda p: {"source": "a"}})
        d.register_bulk("mod_b", {"act": lambda p: {"source": "b"}})

        assert d.dispatch(module="mod_a", action="act", params={})["source"] == "a"
        assert d.dispatch(module="mod_b", action="act", params={})["source"] == "b"
