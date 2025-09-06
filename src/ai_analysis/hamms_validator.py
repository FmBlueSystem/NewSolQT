#!/usr/bin/env python3
"""HAMMS-driven validation utilities.

Treat HAMMS (BPM/Key/Energy) as the technical ground truth and validate
AI classifications against strict ranges and expectations.
"""

from typing import Dict, Any


HAMMS_GENRE_RULES: Dict[str, Any] = {
    # BPM ranges (inclusive)
    "House": {"bpm_min": 118, "bpm_max": 135},
    "Techno": {"bpm_min": 120, "bpm_max": 145},
    "Drum & Bass": {"bpm_min": 160, "bpm_max": 180},
    "Dubstep": {"bpm_min": 138, "bpm_max": 142},
    "Trance": {"bpm_min": 125, "bpm_max": 150},
    "Hip-Hop": {"bpm_min": 70, "bpm_max": 100},
    # Trap can be half-time; allow broad capture but prefer AI to note half-time
    "Trap": {"bpm_min": 65, "bpm_max": 170},
    "Reggaeton": {"bpm_min": 85, "bpm_max": 105},
    "Disco": {"bpm_min": 110, "bpm_max": 135},
    "Boogie": {"bpm_min": 105, "bpm_max": 115},
}

ENERGY_EXPECTATIONS: Dict[str, Any] = {
    "Ambient": {"energy_max": 4},
    "Chill": {"energy_max": 5},
    "House": {"energy_min": 5, "energy_max": 8},
    "Techno": {"energy_min": 6, "energy_max": 9},
    "Trance": {"energy_min": 7, "energy_max": 10},
}


def validate_hamms_genre_compatibility(hamms: Dict[str, Any], ai: Dict[str, Any]) -> Dict[str, Any]:
    """Validate that AI classification respects HAMMS technical facts.

    Args:
        hamms: Dict with 'bpm' (float), 'energy_level' (int 1..10), and optional 'key'.
        ai:    AI classification dict (supports both 'classification' schema or
               the older {'genre': {'primary': ...}} schema).

    Returns:
        Dict with validation details: valid(bool), errors(list[str]), expected(dict).
    """
    bpm = float(hamms.get('bpm') or 0.0)
    energy = hamms.get('energy_level')
    try:
        energy = int(energy) if energy is not None else None
    except Exception:
        energy = None

    # Extract AI primary genre from either schema
    primary = None
    if isinstance(ai.get('classification'), dict):
        primary = ai['classification'].get('primary_genre')
    elif isinstance(ai.get('genre'), dict):
        g = ai['genre']
        primary = g.get('primary') if isinstance(g.get('primary'), str) else None

    errors = []
    expected = {}

    if primary:
        if primary in HAMMS_GENRE_RULES:
            rg = HAMMS_GENRE_RULES[primary]
            expected['bpm_range'] = [rg['bpm_min'], rg['bpm_max']]
            if bpm and not (rg['bpm_min'] <= bpm <= rg['bpm_max']):
                errors.append(f"BPM {bpm:.2f} outside expected range for {primary} ({rg['bpm_min']}-{rg['bpm_max']})")
        if primary in ENERGY_EXPECTATIONS and energy is not None:
            ee = ENERGY_EXPECTATIONS[primary]
            expected['energy'] = ee
            if 'energy_min' in ee and energy < ee['energy_min']:
                errors.append(f"Energy {energy}/10 below expected minimum for {primary} ({ee['energy_min']})")
            if 'energy_max' in ee and energy > ee['energy_max']:
                errors.append(f"Energy {energy}/10 above expected maximum for {primary} ({ee['energy_max']})")
    else:
        errors.append('AI primary genre missing')

    return {
        'valid': len(errors) == 0,
        'errors': errors,
        'expected': expected,
        'observed': {'bpm': bpm, 'energy': energy}
    }
