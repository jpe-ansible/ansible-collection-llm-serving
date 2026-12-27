import yaml
from test_engine_profiles import LEGACY_ROOT


def test_bolt_profiles_share_the_flash_next_runtime_settings():
    generic_profiles = yaml.safe_load((LEGACY_ROOT / "defaults/main/10-profiles.yml").read_text())["llm_profiles"]
    flash_next = generic_profiles["flash-next-small-128k-8"]
    bolt_64k = generic_profiles["nemotron-bolt-64k-16"]
    bolt_256k = generic_profiles["nemotron-bolt-256k-24"]
    assert (bolt_64k["max_model_len"], bolt_64k["max_num_seqs"]) == (65536, 16)
    assert (bolt_256k["max_model_len"], bolt_256k["max_num_seqs"]) == (200000, 24)
    for profile in (bolt_64k, bolt_256k):
        assert {
            key: profile[key]
            for key in ("engine", "flash_attention", "gpu_layers", "kv_cache_dtype")
        } == {
            key: flash_next[key]
            for key in ("engine", "flash_attention", "gpu_layers", "kv_cache_dtype")
        }
