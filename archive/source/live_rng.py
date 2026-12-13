#!/usr/bin/env python3
"""Deterministic RNG deck & deal generator for live multi-agent blind playtests."""
import random, sys, json

DISPATCHES = [
    "01 AMNESTY ACT (Decree: No Perjury challenges while active)",
    "02 IRON SHIELD (Decree: Tied 2nd-place candidates BOTH receive a Shield)",
    "03 DIPLOMATIC IMMUNITY (Decree: Prev Investigator cannot be Cut next round)",
    "04 PUBLIC RECORD (Decree: Investigator must announce if burned card is Decree or Shock)",
    "05 TERM EXTENSION (Decree: Phase-1 candidacy cap increases from 3 to 4)",
    "06 OPEN GALLERY (Decree: On play, Parliament flips 1 Black File card face-up publicly)",
    "07 SUNSHINE ACT (Decree: Open Ballots — all Living votes cast face-up)",
    "08 GAG ORDER (Decree: No Whispers — all Court talk aloud at table)",
    "09 AUSTERITY (Decree: Shields Suspended — 2nd place gets no Immunity)",
    "10 SHADOW VOTE (Decree: Candidates may NOT vote for themselves)",
    "11 RIGGED SLATE (Decree: Max 2 candidates on Slate instead of 3)",
    "12 CROWN OF THORNS (Decree: Investigator cannot accept/hold Pact Seals during Court)",
    "13 SILENT KNIFE (Shock: Timer slams flat immediately; Cut named in silence within 30s)",
    "14 WHISTLEBLOWER (Shock: Everyone holding another player's Clean Seal raises it overhead)",
    "15 AUDIT THE VAULT (Shock: Speaker pulls 1 random Black File card & reads aloud face-up)",
    "16 MOTION OF NO CONFIDENCE (Shock: Repeal ALL active Decrees on Precedent Rail)",
]

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.SystemRandom().randint(100000, 999999)
    rng = random.Random(seed)
    d5_g1 = DISPATCHES[:]
    rng.shuffle(d5_g1)
    d5_g2 = DISPATCHES[:]
    rng.shuffle(d5_g2)
    d3 = DISPATCHES[:]
    rng.shuffle(d3)
    proteges_3p = [4, 5, 6]
    rng.shuffle(proteges_3p)
    d2 = DISPATCHES[:]
    rng.shuffle(d2)
    chairs_2p = [1, 2, 3, 4, 5, 6, 7, 8]
    rng.shuffle(chairs_2p)
    out = {
        "seed": seed,
        "match_5p_game1_deck": d5_g1,
        "match_5p_game2_deck": d5_g2,
        "match_3p_proteges": {"P1_Maya": proteges_3p[0], "P2_Dev": proteges_3p[1], "P3_Chloe": proteges_3p[2]},
        "match_3p_deck": d3,
        "match_2p_backing": {"Alice": sorted(chairs_2p[:3]), "Bob": sorted(chairs_2p[3:6]), "Vault": sorted(chairs_2p[6:])},
        "match_2p_deck": d2,
    }
    print(json.dumps(out, indent=2))
