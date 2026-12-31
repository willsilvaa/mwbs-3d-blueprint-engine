"""Garment Forge fitting validation complement (CYCLE-0003).

Does NOT replace the v295/v296 generation pipeline. Only measurement:
signed clearance with the EFFECTIVE Solidify thickness+offset read from
the measured object's modifier, per-region verdicts. Fitting is NOT
approved by this module: HOLD/WARN are reported as measured.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scanner'))
from anatomical_proximity import REGIONS, summarize  # noqa: E402


def region_offsets(thickness_mm, offset=0.0):
    """Target base-surface signed offset per region.
    clearance = signed + thickness*(offset-1)/2, so the signed base
    target = target_clearance - thickness*(offset-1)/2."""
    inner_disp = thickness_mm * (offset - 1.0) / 2.0
    return {region: {"alvo_folga_interna_mm": alvo,
                     "espessura_mm": thickness_mm,
                     "offset_solidify": offset,
                     "deslocamento_interno_mm": round(inner_disp, 4),
                     "offset_superficie_base_mm": round(alvo - inner_disp, 3),
                     "faixa_mm": [lo, hi]}
            for region, (lo, alvo, hi) in sorted(REGIONS.items())}


def validate_fitting(samples_by_region, thickness_mm, offset=0.0,
                     unknown_by_region=None):
    """samples: {region: [inner_clearance_mm known-sign]}.
    UNKNOWN-sign samples never enter clearance stats; they are counted
    and force at least WARN when present in a region."""
    unknown_by_region = unknown_by_region or {}
    regions, worst = {}, "PASS"
    for region, samples in sorted(samples_by_region.items()):
        band = REGIONS.get(region)
        stats = summarize(samples, band)
        stats["sinal_unknown"] = unknown_by_region.get(region, 0)
        if stats.get("intersecoes_vertices", 0) > 0:
            verdict = "HOLD_INTERSECAO"
        elif band and stats.get("n") and not (band[0] <= stats["mediana_mm"] <= band[2]):
            verdict = "HOLD_MEDIANA_FORA_DA_FAIXA"
        elif band and stats.get("n") and (stats["p5_mm"] < band[0] or stats["p95_mm"] > band[2]):
            verdict = "WARN_PERCENTIS_FORA_DA_FAIXA"
        elif stats["sinal_unknown"] > 0:
            verdict = "WARN_SINAL_UNKNOWN"
        else:
            verdict = "PASS"
        stats["veredito"] = verdict
        regions[region] = stats
        if verdict.startswith("HOLD"):
            worst = "HOLD"
        elif verdict.startswith("WARN") and worst == "PASS":
            worst = "WARN"
    return {"espessura_tecido_mm": thickness_mm,
            "offset_solidify": offset,
            "offsets_alvo": region_offsets(thickness_mm, offset),
            "regioes": regions,
            "veredito_global": worst,
            "fitting_aprovado": False,
            "nota": "medicao apenas; fitting NAO aprovado; geracao v295/v296 nao substituida; sem correcao automatica"}
