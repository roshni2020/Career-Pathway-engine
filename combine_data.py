import pandas as pd

# ── Load files ─────────────────────────────────────────────────────────────
skills = pd.read_csv("Skills.txt", sep="\t")
occ    = pd.read_csv("Occupation Data.txt", sep="\t")

skills.columns = skills.columns.str.strip()
occ.columns    = occ.columns.str.strip()

# ── Auto-detect O*NET code columns ────────────────────────────────────────
skills_code_col = [c for c in skills.columns if "O*NET" in c and "Code" in c][0]
occ_code_col    = [c for c in occ.columns   if "O*NET" in c and "Code" in c][0]

# ── SOC major-group whitelist ─────────────────────────────────────────────
# The first 2 digits of the SOC code identify the major occupational group.
# We keep only groups relevant to a tech/data career platform.
TECH_SOC_PREFIXES = (
    "11",  # Management (IT managers, CTOs, project leads)
    "13",  # Business & Financial (analysts, data/BI roles)
    "15",  # Computer & Mathematical  ← core tech group
    "17",  # Architecture & Engineering
    "19",  # Life, Physical & Social Science (data scientists, researchers)
)

def is_tech_role(soc_code):
    """Return True if the SOC code belongs to a tech-relevant major group."""
    return str(soc_code).strip()[:2] in TECH_SOC_PREFIXES

# Filter both files to tech roles only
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

final.to_csv("final_dataset.csv", index=False)

print(f"\nfinal_dataset.csv saved.")
print(f"  Total rows    : {len(final)}")
print(f"  Unique roles  : {final['Role'].nunique()}")
print(f"  Unique skills : {final['Skill'].nunique()}")
print(f"  Min importance: {final['Importance'].min()}")
print(f"\nSample roles:")
print(final["Role"].drop_duplicates().head(20).to_string(index=False))