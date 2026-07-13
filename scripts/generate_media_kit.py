import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to sys.path so we can import modules correctly
sys.path.append(str(Path(__file__).resolve().parent.parent))

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

import bot.config as config
import bot.database as database

def fetch_performance_metrics():
    """Fetch performance logs from the database. Fall back to mock data if empty."""
    metrics = {
        "report_date": datetime.now().strftime("%Y-%m-%d"),
        "total_posts": 0,
        "total_comments": 0,
        "responded_comments": 0,
        "unique_commenters": 0,
        "ai_response_rate": 100.0,
        "avg_comments_per_post": 0.0,
        "is_mock": False
    }
    
    try:
        conn = database.get_db_connection()
        with conn.cursor() as cur:
            # Query posts count
            cur.execute("SELECT COUNT(*) FROM posts;")
            metrics["total_posts"] = cur.fetchone()[0]
            
            # Query total comments & response count
            cur.execute("""
                SELECT COUNT(*), 
                       SUM(CASE WHEN responded = TRUE THEN 1 ELSE 0 END),
                       COUNT(DISTINCT commenter_user_id)
                FROM comment_logs;
            """)
            totals = cur.fetchone()
            if totals and totals[0] > 0:
                metrics["total_comments"] = totals[0]
                metrics["responded_comments"] = totals[1] or 0
                metrics["unique_commenters"] = totals[2] or 0
            
        conn.close()
        
        # Calculate rates
        if metrics["total_comments"] > 0:
            metrics["ai_response_rate"] = (metrics["responded_comments"] / metrics["total_comments"]) * 100
        if metrics["total_posts"] > 0:
            metrics["avg_comments_per_post"] = metrics["total_comments"] / metrics["total_posts"]
            
    except Exception as e:
        print(f"Database error during metric collection: {e}. Switching to mock fallback...")
        metrics["is_mock"] = True

    # Fallback to mock data if no database logs are present (useful for fresh installs)
    if metrics["total_posts"] == 0 or metrics["is_mock"]:
        metrics["total_posts"] = 42
        metrics["total_comments"] = 389
        metrics["responded_comments"] = 385
        metrics["unique_commenters"] = 127
        metrics["ai_response_rate"] = 98.9
        metrics["avg_comments_per_post"] = 9.26
        metrics["is_mock"] = True
        
    return metrics

def generate_pdf_report(dest_path: str):
    """Generate a clean, high-premium PDF Advertiser Performance Kit."""
    metrics = fetch_performance_metrics()
    
    # Establish document layout
    doc = SimpleDocTemplate(
        dest_path,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    
    # Define cohesive, modern style palettes (Navy blue, teal accent, cool dark tones)
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#0F172A'), # Charcoal/Navy
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B'), # Slate gray
        spaceAfter=20
    )
    
    heading2_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#0284C7'), # Light Blue / Teal
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor('#334155') # Dark gray
    )
    
    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155'),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=5
    )

    story = []
    
    # Title Section
    story.append(Paragraph("Be In 21st Century (21-Asrda Yashang)", title_style))
    story.append(Paragraph(f"B2B Reklama beruvchilar uchun media-kit & hisobot  |  Sana: {metrics['report_date']}", subtitle_style))
    
    # Project Concept Intro
    intro_p = (
        "<b>21-Asrda Yashang</b> — bu O'zbekiston startap va texnologiyalar ekotizimining faol a'zolari, "
        "dasturchilar, frilanserlar va tadbirkorlarni birlashtirgan Telegram hamjamiyatidir. Biz jahondagi eng oldi "
        "AI, biznes va startap videolarini o'zbek tiliga moslashtirib, tahliliy maqolalar shaklida ulashamiz. "
        "Hamjamiyatimizning eng katta farqi - <b>Sun'iy Intellekt (AI) Mentori</b> guruhdagi har bir izohga o'z vaqtida "
        "Professional ohangda javob qaytaradi va muhokamalarni rag'batlantiradi."
    )
    story.append(Paragraph(intro_p, body_style))
    story.append(Spacer(1, 15))
    
    # Add a visual flag if using mock data
    if metrics["is_mock"]:
        mock_p = "<i>⚠️ Eslatma: Ushbu hisobot namunaviy ko'rsatkichlar asosida generatsiya qilindi (Ma'lumotlar omborida yetarli faollik tarixi mavjud emas).</i>"
        story.append(Paragraph(mock_p, ParagraphStyle('MockAlert', parent=body_style, textColor=colors.HexColor('#EA580C'))))
        story.append(Spacer(1, 10))
        
    # Metrics Table Header
    story.append(Paragraph("Asosiy Hamjamiyat Ko'rsatkichlari (Key Metrics)", heading2_style))
    
    # Build Table Matrix
    data = [
        ["Ko'rsatkich (Metric)", "Qiymati (Value)", "Tavsifi (Description)"],
        ["Jami AI postlar", f"{metrics['total_posts']}", "Biznes/AI yo'nalishidagi tahliliy darslar soni"],
        ["Jami izohlar (Comments)", f"{metrics['total_comments']}", "Munozara guruhidagi jami foydalanuvchi izohlari"],
        ["AI mentor javoblari", f"{metrics['responded_comments']}", "Mentor tomonidan qaytarilgan izohlar soni"],
        ["Faol auditoriya", f"{metrics['unique_commenters']} ta", "Izoh qoldirgan noyob foydalanuvchilar"],
        ["Mentor javob ko'rsatkichi", f"{metrics['ai_response_rate']:.1f}%", "Izohlarga mentor javob berish ulushi"],
        ["O'rtacha izohlar/post", f"{metrics['avg_comments_per_post']:.1f} ta", "Har bir post ostida qoldirilgan fikrlar soni"]
    ]
    
    t = Table(data, colWidths=[150, 100, 250])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0F172A')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('TOPPADDING', (0,0), (-1,0), 8),
        ('ALIGN', (0,0), (-1,0), 'LEFT'),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E2E8F0')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9.5),
        ('TEXTCOLOR', (0,1), (-1,-1), colors.HexColor('#334155')),
        ('BOTTOMPADDING', (0,1), (-1,-1), 6),
        ('TOPPADDING', (0,1), (-1,-1), 6),
        # Highlight AI response rate and active audience in table
        ('FONTNAME', (0,5), (1,5), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0,5), (1,5), colors.HexColor('#0284C7')),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Sponsorship Packages
    story.append(Paragraph("Reklama va Integratsiya Imkoniyatlari (Ad Formats)", heading2_style))
    story.append(Paragraph("• <b>Nativ Sponsor Reklamasi:</b> Kundalik AI postning yakuniy takeaways qismiga hamkor brend xizmatlarini mentor nutqi tarzida integratsiya qilish.", bullet_style))
    story.append(Paragraph("• <b>Affiliate Havolalar:</b> Foydalanuvchilar izohlarda tegishli kalit so'zlarni (masalan, notion, hosting) yozganida, AI mentor ularga reklama beruvchining havolasini chiroyli tarzda tavsiya qiladi.", bullet_style))
    story.append(Paragraph("• <b>Eksklyuziv Sponsorlik:</b> Guruh banneri va maxsus haftalik AI keyslar tayyorlash.", bullet_style))
    
    story.append(Spacer(1, 25))
    story.append(Paragraph("Biz bilan bog'lanish: @bein21stcentury_bot", ParagraphStyle('ContactText', parent=body_style, fontName='Helvetica-Bold', alignment=1)))
    
    # Build Document
    doc.build(story)
    print(f"Advertiser PDF compiled successfully at: {dest_path}")

if __name__ == "__main__":
    output_filename = "media_kit_report.pdf"
    if len(sys.argv) > 1:
        output_filename = sys.argv[1]
    
    generate_pdf_report(output_filename)
