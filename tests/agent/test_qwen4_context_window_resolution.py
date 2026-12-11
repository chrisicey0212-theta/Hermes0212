"""qwen4-max is a 1M-context model, not the 128K ``qwen`` family catch-all.

The Token Plan endpoint rejects an over-limit prompt with
``Range of input length should be [1, 983616]`` (a 1M window less the output reserve), and
QwenCloud's client guides state 1,000,000 context. Before the explicit entry existed the
longest-key-first family scan matched only ``qwen`` → 131,072, so a 1M model was compressed
at 128K and long sessions lost context they were entitled to keep.
"""
from agent.model_metadata import DEFAULT_CONTEXT_LENGTHS, get_model_context_length


def test_qwen4_max_resolves_to_its_own_entry_not_the_qwen_catch_all():
    assert get_model_context_length("qwen4-max", provider="custom") == DEFAULT_CONTEXT_LENGTHS["qwen4-max"]
    assert DEFAULT_CONTEXT_LENGTHS["qwen4-max"] == 1_000_000
    assert DEFAULT_CONTEXT_LENGTHS["qwen4-max"] > DEFAULT_CONTEXT_LENGTHS["qwen"]


def test_relay_prefixed_qwen4_max_slug_still_hits_the_specific_entry():
    """A relay that prefixes the vendor slug must not fall back to the shorter ``qwen`` key."""
    assert get_model_context_length("qwen-qwen4-max", provider="custom") == 1_000_000


def test_deepseek_dated_snapshot_inherits_the_1m_family_entry():
    """``-1017`` is a dated snapshot of ``deepseek-v4.1-flash``; it must inherit 1M, not 128K."""
    assert get_model_context_length("deepseek-v4.1-flash-1017", provider="custom") == 1_000_000
