import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from core.utils import is_tech_soc as is_tech_role

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# ── Load files ─────────────────────────────────────────────────────────────
skills = pd.read_csv(os.path.join(_DATA_DIR, "Skills.txt"), sep="\t")
occ    = pd.read_csv(os.path.join(_DATA_DIR, "Occupation Data.txt"), sep="\t")

skills.columns = skills.columns.str.strip()
occ.columns    = occ.columns.str.strip()

# ── Auto-detect O*NET code columns ────────────────────────────────────────
skills_code_col = [c for c in skills.columns if "O*NET" in c and "Code" in c][0]
occ_code_col    = [c for c in occ.columns   if "O*NET" in c and "Code" in c][0]

# Filter both files to tech roles only — see utils.is_tech_soc for the
# SOC major-group whitelist.
tech_mask_skills = skills[skills_code_col].apply(is_tech_role)
tech_mask_occ    = occ[occ_code_col].apply(is_tech_role)

skills_tech = skills[tech_mask_skills].copy()
occ_tech    = occ[tech_mask_occ].copy()

print(f"Skills rows  : {len(skills)} → {len(skills_tech)} after tech filter")
print(f"Occupation rows: {len(occ)} → {len(occ_tech)} after tech filter")

# ── Keep only Importance rows with meaningful scores ──────────────────────
skills_tech = skills_tech[skills_tech["Scale ID"] == "IM"]
skills_tech = skills_tech[skills_tech["Data Value"] >= 2.5]

# ── Merge ─────────────────────────────────────────────────────────────────
merged = pd.merge(
    skills_tech, occ_tech,
    left_on=skills_code_col,
    right_on=occ_code_col
)

# ── Final cleanup ─────────────────────────────────────────────────────────
final = merged[["Title", "Element Name", "Data Value"]].copy()
final.columns = ["Role", "Skill", "Importance"]
final = final.drop_duplicates()

final.to_csv(os.path.join(_DATA_DIR, "final_dataset.csv"), index=False)

print(f"\nfinal_dataset.csv saved.")
print(f"  Total rows    : {len(final)}")
print(f"  Unique roles  : {final['Role'].nunique()}")
print(f"  Unique skills : {final['Skill'].nunique()}")
print(f"  Min importance: {final['Importance'].min()}")
print(f"\nSample roles:")
print(final["Role"].drop_duplicates().head(20).to_string(index=False))