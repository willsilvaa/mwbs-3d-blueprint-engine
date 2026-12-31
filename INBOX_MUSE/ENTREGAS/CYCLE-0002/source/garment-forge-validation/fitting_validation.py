"""Garment Forge fitting validation complement (CYCLE-0002).

Does NOT replace the v295/v296 Garment Forge generation pipeline
(airframe_builder + extrusion_garment_builder). Surface generation stays
where it is; this module only adds the measurement stage the CYCLE-0001
audit asked for: signed distance and per-region offsets, with fabric
thickness separated from external clearance. It consumes samples produced
by source/scanner/anatomical_proximity.py and emits a verdict per region.
No geometry is created or corrected here.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scanner'))
from anatomical_proximity import REGIONS, summarize  # noqa: E402


def region_offsets(thickness_mm):
    """Target base-surface offset per region = target clearance + half
    thickness. Generation (v295/v296) may consume these as targets;
    validation compares measured clearance against the same band."""
    return {region: {"alvo_folga_interna_mm": alvo,
                     "espessura_mm": thickness_mm,
                     "offset_superficie_base_mm": round(alvo + thickness_mm / 2, 3),
                     "faixa_mm": [lo, hi]}
            for region, (lo, alvo, hi) in sorted(REGIONS.items())}


def validate_fitting(samples_by_region, thickness_mm):
    """samples_by_region: {region: [inner_clearance_mm, ...]}.
    Returns per-region stats + verdict. HOLD if any intersection or if
    median outside band; WARN if p5/p95 outside band; else PASS region.
    Global verdict is the worst region (never promoted silently)."""
    regions = {}
    worst = "PASS"
    for region, samples in sorted(samples_by_region.items()):
        band = REGIONS.get(region)
        stats = summarize(samples, band)
        if stats.get("intersecoes_vertices", 0) > 0:
            verdict = "HOLD_INTERSECAO"
        elif band and not (band[0] <= stats["mediana_mm"] <= band[2]):
            verdict = "HOLD_MEDIANA_FORA_DA_FAIXA"
        elif band and (stats["p5_mm"] < band[0] or stats["p95_mm"] > band[2]):
            verdict = "WARN_PERCENTIS_FORA_DA_FAIXA"
        else:
            verdict = "PASS"
        stats["veredito"] = verdict
        regions[region] = stats
        if verdict.startswith("HOLD"):
            worst = "HOLD"
        elif verdict.startswith("WARN") and worst == "PASS":
            worst = "WARN"
    return {"espessura_tecido_mm": thickness_mm,
            "offsets_alvo": region_offsets(thickness_mm),
            "regioes": regions,
            "veredito_global": worst,
            "nota": "validacao complementar; geracao v295/v296 nao substituida; sem correcao automatica"}
