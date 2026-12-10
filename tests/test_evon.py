from google.adk.models.registry import LLMRegistry

from gnani_adk import Gnani


def test_explicit_registry_and_key_redaction():
    model = Gnani(api_key="sensitive")
    assert "sensitive" not in repr(model)
    assert "sensitive" not in model.model_dump_json()
    LLMRegistry.register(Gnani)
    assert isinstance(LLMRegistry.new_llm("evon-v3.5"), Gnani)
    assert LLMRegistry.resolve("gemini-2.5-flash") is not Gnani
