import yaml
from test_engine_profiles import LEGACY_ROOT


def test_qwen4_medium_profile_uses_no_mmap_for_the_cpu_ram_ngram_table():
    profiles = yaml.safe_load(
        (LEGACY_ROOT / "defaults/main/10-profiles.yml").read_text(encoding="utf-8")
    )["llm_profiles"]
    profile = profiles["qwen4-35b-a3b-ud-q6-k-xl"]
    assert profile["engine"] == "llama_cpp"
    assert profile["kv_total_tokens"] == 1523712
    assert profile["flash_attention"] is True
    assert profile["gpu_layers"] == 99
    assert profile["kv_cache_dtype"] == "q8_0"
    assert profile["llamacpp_cache_ram_mib"] == 8192
    assert profile["extra_args"] == [
        "--load-mode",
        "none",
        "-ot",
        "per_layer_token_embd=CPU",
        "--kv-unified",
        "--ctx-checkpoints",
        "32",
        "--spec-type",
        "draft-mtp",
        "--spec-draft-n-max",
        "2",
        "-ctkd",
        "q8_0",
        "-ctvd",
        "q8_0",
    ]
    floor = profile["floor"].copy()
    evidence = floor.pop("evidence")
    assert evidence.startswith("2026-12-04 llama-bench b12969")
    assert "UD-Q6_K_XL, -ngl 99 -fa 1 -lm none" in evidence
    assert "2 passes x 3 repeats: pp4096 2070-2366 t/s, tg128 173-176 t/s" in evidence
    assert "TTFT bound derived from pp4096" in evidence
    assert floor == {
        "concurrency": 1,
        "input_len": 4096,
        "output_len": 128,
        "min_tok_s_per_agent": 150,
        "max_ttft_p90_ms": 2500,
    }
