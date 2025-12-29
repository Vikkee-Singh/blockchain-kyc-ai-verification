from datetime import datetime
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.dml.color import RGBColor

TITLE = "Blockchain + AI for KYC Verification"
SUBTITLE = "M.Tech Thesis Presentation"
AUTHOR = ""
DATE_STR = datetime.now().strftime("%d %B %Y")

# Helper to add a title + bullets slide
def add_bullets_slide(prs, title, bullets):
    layout = prs.slide_layouts[1]  # Title and Content
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title
    tf = slide.placeholders[1].text_frame
    tf.clear()
    for i, bullet in enumerate(bullets):
        if i == 0:
            tf.text = bullet
        else:
            p = tf.add_paragraph()
            p.text = bullet
            p.level = 0
    return slide

# Helper to add a section header slide
def add_section_slide(prs, title):
    layout = prs.slide_layouts[2]  # Section Header
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title
    return slide

# Helper to add a title-only slide with subtext
def add_title_only(prs, title, lines):
    layout = prs.slide_layouts[5]  # Title Only
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title
    left = Inches(1.0)
    top = Inches(2.0)
    width = Inches(8.0)
    height = Inches(4.0)
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.clear()
    for i, line in enumerate(lines):
        if i == 0:
            tf.text = line
        else:
            p = tf.add_paragraph()
            p.text = line
            p.level = 0
    return slide


def build_presentation(output_path: str):
    prs = Presentation()
    # Title slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    slide.shapes.title.text = TITLE
    subtitle = slide.placeholders[1]
    subtitle.text = f"{SUBTITLE}\n{DATE_STR}"

    # Agenda
    add_bullets_slide(prs, "Agenda", [
        "Problem Statement & Objectives",
        "Methodology",
        "AI Model",
        "Framework Architecture",
        "Blockchain & AI Modules",
        "Results & Demo",
        "Improvements & Next Steps",
        "Conclusion"
    ])

    # Problem Statement & Objectives
    add_bullets_slide(prs, "Problem Statement & Objectives", [
        "Enable trustworthy KYC verification leveraging AI and blockchain.",
        "Automate document analysis (OCR + fraud detection).",
        "Provide tamper-evident audit trail on-chain and IPFS.",
        "Deliver a developer-friendly API and frontend for demo.",
    ])

    # Methodology
    add_bullets_slide(prs, "Methodology", [
        "Ingest JPEG/PDF → Preprocess (CLAHE, denoise, sharpen).",
        "OCR extraction via Tesseract + structured field parsing.",
        "Fraud detection: image quality, template checks, pattern rules.",
        "Metadata analysis: EXIF/PDF headers, timestamps, DPI, signatures.",
        "Overall authenticity confidence: 1 − fraud_score.",
        "Optionally record results to IPFS and blockchain for audit.",
    ])

    # AI Model
    add_bullets_slide(prs, "AI Model", [
        "OCR: `OCREngine` with adaptive thresholding, psm/oem per doc type.",
        "Fraud Detector: heuristics + IsolationForest fallback.",
        "Signals: Laplacian variance, compression artifacts, noise level.",
        "Template & feature checks: edge density, corners, text density.",
        "Text consistency: confidence variance, suspicious sequences (e.g., 987654321).",
        "Metadata-based indicators: editing software, EXIF/PDF time anomalies, DPI.",
    ])

    # Framework Architecture
    add_bullets_slide(prs, "Framework Architecture", [
        "Backend: Flask API (JWT, CORS, SQLAlchemy).",
        "Routes: auth, documents, verification, blockchain, admin.",
        "AI modules: `DocumentProcessor`, `OCREngine`, `FraudDetector`.",
        "Optional: Celery/Redis for async tasks (sync fallback in dev).",
        "Storage & audit: IPFS client + blockchain client (demo or Ganache).",
        "Frontend: React + MUI for dashboards and flows.",
    ])

    # Blockchain & AI Modules
    add_bullets_slide(prs, "Blockchain & AI Modules", [
        "AI: Computes authenticity confidence and fraud indicators.",
        "Blockchain: Stores audit proofs (tx hashes, IPFS references).",
        "Identity consent: register/grant/revoke with audit trail.",
        "Benefit: Tamper evidence and verifiable provenance of checks.",
    ])

    # Verification Workflow
    add_bullets_slide(prs, "Verification Workflow", [
        "Upload → Preprocess → OCR → Fraud Detection → Confidence.",
        "Complete verification: status, indicators, structured fields.",
        "Optional: IPFS upload & on-chain record of verification summary.",
        "Frontend: Documents/Verifications/Blockchain dashboards updated.",
    ])

    # Results & Demo
    add_bullets_slide(prs, "Results & Demo", [
        "Reliable processing even without Celery (sync fallback).",
        "Confidence reflects authenticity (near 1.0 for valid docs).",
        "Fraud flags and indicators surfaced in UI and API.",
        "Blockchain/IPFS demo clients used if services unavailable.",
    ])

    # Improvements & Next Steps
    add_bullets_slide(prs, "Improvements & Next Steps", [
        "Add ELA (Error Level Analysis) and advanced template matching.",
        "Integrate multimodal LLM (e.g., GPT-4o) for qualitative checks.",
        "Train doc-type specific models; calibrate thresholds per dataset.",
        "Enhance verification UI with detailed metrics and explanations.",
        "Hardening: production Redis/Celery, observability, and rate-limiting.",
    ])

    # Conclusion
    add_bullets_slide(prs, "Conclusion", [
        "AI + Blockchain delivers trustworthy, explainable KYC verification.",
        "Hybrid approach combines algorithmic signals with verifiable audits.",
        "System is modular, extensible, and ready for realistic upgrades.",
        "Roadmap: stronger AI, formal audits, and compliance integrations.",
    ])

    # References & Repo
    add_title_only(prs, "References & Repo", [
        "Repo structure: backend, AI modules, blockchain clients, React frontend.",
        "Docs: README, architecture, API guide, environment setup.",
        "Demo: local/dev modes with safe fallbacks for services.",
    ])

    prs.save(output_path)


if __name__ == "__main__":
    build_presentation("docs/mtech_thesis_presentation.pptx")
