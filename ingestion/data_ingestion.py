import os
import json
import pandas as pd
import pdfplumber

# ==================================================
# CONFIGURATION
# ==================================================
BASE_DIR = "Data Collection"
PAPERS_DIR = os.path.join(BASE_DIR, "Research Papers")
ABSTRACTS_DIR = os.path.join(BASE_DIR, "Abstracts")
METADATA_FILE = os.path.join(BASE_DIR, "Metadata.xlsx")
REFERENCES_FILE = os.path.join(BASE_DIR, "References.xlsx")
OUTPUT_DIR = "output"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "ingested_papers.json")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================================================
# HELPER FUNCTION: PDF TEXT EXTRACTION
# ==================================================
def extract_text_from_pdf(pdf_path):
    if not os.path.exists(pdf_path):
        print(f"⚠️ File not found: {pdf_path}")
        return ""

    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + " "

    return text.replace("\n", " ").strip()

# ==================================================
# LOAD EXCEL FILES
# ==================================================
print("📊 Loading metadata and references...")

metadata_df = pd.read_excel(METADATA_FILE)
references_df = pd.read_excel(REFERENCES_FILE)

# ✅ NORMALIZE COLUMN NAMES (CRITICAL)
metadata_df.columns = metadata_df.columns.str.strip().str.lower()
references_df.columns = references_df.columns.str.strip().str.lower()

papers_data = []

# ==================================================
# DATA INGESTION
# ==================================================
for _, meta_row in metadata_df.iterrows():

    paper_id = str(meta_row["paper id"]).strip()

    print(f"\n🔄 Ingesting {paper_id}...")

    # ---------------------------
    # FILE PATHS
    # ---------------------------
    paper_pdf_path = os.path.join(PAPERS_DIR, f"{paper_id}.pdf")
    abstract_pdf_path = os.path.join(ABSTRACTS_DIR, f"{paper_id} Abstract.pdf")

    # ---------------------------
    # EXTRACT TEXT
    # ---------------------------
    full_text = extract_text_from_pdf(paper_pdf_path)
    abstract_text = extract_text_from_pdf(abstract_pdf_path)

    # ---------------------------
    # HANDLE EMPTY CITATION COUNT
    # ---------------------------
    citation_value = meta_row.get("citation count", 0)
    if pd.isna(citation_value):
        citation_value = 0

    # ---------------------------
    # METADATA
    # ---------------------------
    metadata = {
        "paper_title": meta_row["paper title"],
        "authors": [a.strip() for a in str(meta_row["authors"]).split(",")],
        "author_affiliations": meta_row["author affiliations/institutions"],
        "paper_link": meta_row["paper link"],
        "publication_year": int(meta_row["publication year"]),
        "journal_or_conference": meta_row["journal/conference name"],
        "doi": meta_row["doi"],
        "keywords": [k.strip() for k in str(meta_row["keywords"]).split(",")],
        "citation_count": int(citation_value)
    }

    # ---------------------------
    # REFERENCES
    # ---------------------------
    ref_rows = references_df[
        references_df["paper id"].astype(str).str.strip() == paper_id
    ]

    references = []
    for _, ref in ref_rows.iterrows():
        references.append({
            "reference_id": ref["reference id"],
            "reference_title": ref["reference title"],
            "reference_link": ref["reference link"]
        })

    # ---------------------------
    # FINAL PAPER OBJECT
    # ---------------------------
    paper_json = {
        "paper_id": paper_id,
        "metadata": metadata,
        "abstract_text": abstract_text,
        "full_text": full_text,
        "references": references
    }

    papers_data.append(paper_json)

# ==================================================
# SAVE OUTPUT JSON
# ==================================================
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(papers_data, f, indent=4, ensure_ascii=False)

print("\n✅ Data ingestion completed successfully!")
print(f"📄 Output saved at: {OUTPUT_FILE}")
