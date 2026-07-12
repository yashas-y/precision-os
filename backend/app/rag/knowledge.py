"""Curated clinical knowledge base.

A small, hand-checked library of guideline/education snippets from public
authoritative sources (USPSTF, ADA, ACC/AHA, NIH, FDA). Indexed into the
shared `knowledge` vector corpus at startup so every answer can carry at
least one authoritative citation even fully offline.

Production path: a content pipeline that ingests full guideline documents
with versioning and review dates.
"""
from __future__ import annotations

from app.rag.store import get_store

# Each entry: (text, title, source, url)
KNOWLEDGE_SNIPPETS: list[tuple[str, str, str, str]] = [
    ("Ferritin is the most sensitive early indicator of iron deficiency. Ferritin below 15 ng/mL is diagnostic of iron deficiency in adults, and values in the low-normal range (15-30 ng/mL) with symptoms such as fatigue may warrant iron studies. Declining ferritin over serial measurements suggests progressive depletion of iron stores before anemia develops.",
     "Iron-Deficiency Anemia — Causes and Diagnosis", "NIH / NHLBI", "https://www.nhlbi.nih.gov/health/anemia/iron-deficiency-anemia"),
    ("Hemoglobin A1c of 5.7 to 6.4 percent indicates prediabetes; 6.5 percent or higher on two separate tests indicates diabetes. For people with prediabetes, intensive lifestyle intervention (weight loss of 7 percent and 150 minutes per week of moderate activity) reduces progression to type 2 diabetes by 58 percent.",
     "Standards of Care in Diabetes — Diagnosis and Prevention", "American Diabetes Association", "https://diabetesjournals.org/care/issue/47/Supplement_1"),
    ("The USPSTF recommends screening for prediabetes and type 2 diabetes in adults aged 35 to 70 years who have overweight or obesity, with repeat screening every 3 years if results are normal.",
     "Screening for Prediabetes and Type 2 Diabetes", "USPSTF", "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/screening-for-prediabetes-and-type-2-diabetes"),
    ("Mild ALT elevations (less than 5 times the upper limit of normal) are commonly caused by medications, alcohol, and nonalcoholic fatty liver disease. Transient elevations often resolve; persistent elevation beyond 6 months warrants further evaluation.",
     "Liver Function Tests — Interpreting Abnormal Results", "NIH / MedlinePlus", "https://medlineplus.gov/lab-tests/alt-blood-test/"),
    ("For adults with elevated LDL cholesterol, the ACC/AHA guideline recommends estimating 10-year atherosclerotic cardiovascular disease (ASCVD) risk to guide statin therapy decisions. Statin therapy typically lowers LDL-C by 30 to 50 percent depending on intensity.",
     "Guideline on the Management of Blood Cholesterol", "ACC/AHA", "https://www.ahajournals.org/doi/10.1161/CIR.0000000000000625"),
    ("Statins are generally well tolerated. The FDA label advises checking liver enzymes if symptoms of liver injury appear, and warns of a small increase in HbA1c and muscle-related side effects, which are reversible on discontinuation.",
     "Atorvastatin — Prescribing Information Highlights", "FDA", "https://www.accessdata.fda.gov/drugsatfda_docs/label/2019/020702s073lbl.pdf"),
    ("NSAIDs such as ibuprofen can reduce the antihypertensive effect of ACE inhibitors and increase the risk of acute kidney injury, particularly in volume-depleted patients. The combination of an NSAID, an ACE inhibitor, and a diuretic ('triple whammy') carries the highest risk.",
     "NSAID Drug Interactions — ACE Inhibitors", "FDA prescribing information", "https://dailymed.nlm.nih.gov/dailymed/"),
    ("Vitamin D deficiency (25-OH vitamin D below 20 ng/mL) and insufficiency (20-29 ng/mL) are common. Supplementation with 1000-2000 IU daily of vitamin D3 typically restores levels within 3 months; repeat testing confirms response.",
     "Vitamin D Fact Sheet for Health Professionals", "NIH Office of Dietary Supplements", "https://ods.od.nih.gov/factsheets/VitaminD-HealthProfessional/"),
    ("The USPSTF recommends blood pressure screening in all adults 18 and older, cervical cancer screening every 3-5 years for women 21-65, breast cancer screening (mammography) every 2 years for women 40-74, and colorectal cancer screening starting at age 45.",
     "A and B Recommendations — Adult Preventive Screening", "USPSTF", "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics/uspstf-a-and-b-recommendations"),
    ("TSH is the single best screening test for thyroid dysfunction. TSH between 0.4 and 4.5 mIU/L is generally normal; values outside this range should be repeated with free T4 before any conclusion is drawn.",
     "TSH (Thyroid-Stimulating Hormone) Test", "NIH / MedlinePlus", "https://medlineplus.gov/lab-tests/tsh-thyroid-stimulating-hormone-test/"),
    ("Heavy menstrual bleeding is the most common cause of iron deficiency in premenopausal women. Oral iron supplementation (e.g., ferrous sulfate 325 mg) taken every other day may improve absorption and tolerability compared with daily dosing.",
     "Iron Fact Sheet for Health Professionals", "NIH Office of Dietary Supplements", "https://ods.od.nih.gov/factsheets/Iron-HealthProfessional/"),
    ("An estimated glomerular filtration rate (eGFR) of 90 or above is normal; 60-89 with no kidney damage markers is usually not chronic kidney disease. Trends matter more than single values, and NSAID use should be reviewed when eGFR declines.",
     "Estimated Glomerular Filtration Rate (eGFR)", "NIH / NIDDK", "https://www.niddk.nih.gov/health-information/professionals/clinical-tools-patient-management/kidney-disease/laboratory-evaluation/glomerular-filtration-rate"),
]


async def ensure_knowledge_indexed() -> None:
    """Idempotently index the curated snippets into the shared corpus."""
    store = get_store("knowledge")
    if len(store._records) >= len(KNOWLEDGE_SNIPPETS):  # already indexed
        return
    texts = [t for t, *_ in KNOWLEDGE_SNIPPETS]
    metas = [{"title": title, "source": source, "url": url}
             for _, title, source, url in KNOWLEDGE_SNIPPETS]
    await store.add(texts, metas)
