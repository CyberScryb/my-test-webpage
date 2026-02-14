"""
File exporter for generated books.
Creates EPUB, DOCX, and PDF formats with proper metadata and styling.
"""

import os
import uuid
from datetime import datetime

from ebooklib import epub
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY


class FileExporter:
    def export_all(
        self,
        title: str,
        author: str,
        chapters: list[dict],
        blurb: str,
        keywords: list[str],
        cover_path: str | None,
        output_dir: str,
    ) -> dict[str, str]:
        """Export book in all required formats. Returns dict of format -> filepath."""
        paths = {}
        safe_title = "".join(c if c.isalnum() or c in " -_" else "" for c in title)[:50].strip()

        paths["epub"] = self._export_epub(
            title, author, chapters, blurb, keywords, cover_path, output_dir, safe_title
        )
        paths["docx"] = self._export_docx(
            title, author, chapters, output_dir, safe_title
        )
        paths["pdf"] = self._export_pdf(
            title, author, chapters, output_dir, safe_title
        )

        return paths

    # ----- EPUB -----
    def _export_epub(
        self,
        title: str,
        author: str,
        chapters: list[dict],
        blurb: str,
        keywords: list[str],
        cover_path: str | None,
        output_dir: str,
        safe_title: str,
    ) -> str:
        book = epub.EpubBook()

        # Metadata
        book.set_identifier(f"bookgen-{uuid.uuid4().hex[:8]}")
        book.set_title(title)
        book.set_language("en")
        book.add_author(author)
        book.add_metadata("DC", "description", blurb)
        book.add_metadata("DC", "date", datetime.now().strftime("%Y-%m-%d"))
        for kw in keywords:
            book.add_metadata("DC", "subject", kw)

        # CSS styling
        css_content = """
        body {
            font-family: Georgia, "Times New Roman", serif;
            line-height: 1.6;
            color: #222;
            margin: 1em;
        }
        h1 {
            font-size: 1.8em;
            text-align: center;
            margin-top: 2em;
            margin-bottom: 1em;
            color: #1a1a1a;
            border-bottom: 1px solid #ccc;
            padding-bottom: 0.3em;
        }
        h2 {
            font-size: 1.4em;
            text-align: center;
            margin-top: 1.5em;
            margin-bottom: 0.8em;
            color: #333;
        }
        p {
            text-indent: 1.5em;
            margin: 0.3em 0;
            text-align: justify;
        }
        p:first-of-type {
            text-indent: 0;
        }
        .title-page {
            text-align: center;
            padding-top: 30%;
        }
        .title-page h1 {
            font-size: 2.5em;
            border: none;
        }
        .title-page .author {
            font-size: 1.2em;
            color: #666;
            margin-top: 2em;
        }
        """
        style = epub.EpubItem(
            uid="style",
            file_name="style/default.css",
            media_type="text/css",
            content=css_content,
        )
        book.add_item(style)

        # Cover image
        if cover_path and os.path.exists(cover_path):
            with open(cover_path, "rb") as f:
                cover_data = f.read()
            book.set_cover("cover.png", cover_data)

        # Title page
        title_page = epub.EpubHtml(
            title="Title Page",
            file_name="title.xhtml",
            lang="en",
        )
        title_page.content = f"""
        <div class="title-page">
            <h1>{title}</h1>
            <p class="author">by {author}</p>
        </div>
        """
        title_page.add_item(style)
        book.add_item(title_page)

        # Chapters
        epub_chapters = []
        for ch in chapters:
            chapter = epub.EpubHtml(
                title=f"Chapter {ch['number']}: {ch['title']}",
                file_name=f"chapter_{ch['number']:02d}.xhtml",
                lang="en",
            )
            # Convert plain text to HTML paragraphs
            paragraphs = ch["text"].split("\n\n")
            html_paragraphs = "\n".join(
                f"<p>{p.strip()}</p>" for p in paragraphs if p.strip()
            )
            chapter.content = f"""
            <h2>Chapter {ch['number']}: {ch['title']}</h2>
            {html_paragraphs}
            """
            chapter.add_item(style)
            book.add_item(chapter)
            epub_chapters.append(chapter)

        # Table of contents
        book.toc = [title_page] + epub_chapters

        # Spine
        book.spine = ["nav", title_page] + epub_chapters

        # Navigation
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())

        filepath = os.path.join(output_dir, f"{safe_title}.epub")
        epub.write_epub(filepath, book)
        return filepath

    # ----- DOCX -----
    def _export_docx(
        self,
        title: str,
        author: str,
        chapters: list[dict],
        output_dir: str,
        safe_title: str,
    ) -> str:
        doc = Document()

        # Title page
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(title)
        title_run.font.size = Pt(28)
        title_run.bold = True
        title_run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

        author_para = doc.add_paragraph()
        author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        author_run = author_para.add_run(f"by {author}")
        author_run.font.size = Pt(16)
        author_run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        doc.add_page_break()

        # Chapters
        for ch in chapters:
            heading = doc.add_heading(f"Chapter {ch['number']}: {ch['title']}", level=1)

            paragraphs = ch["text"].split("\n\n")
            for p_text in paragraphs:
                stripped = p_text.strip()
                if stripped:
                    para = doc.add_paragraph(stripped)
                    para.paragraph_format.first_line_indent = Inches(0.5)
                    para.paragraph_format.space_after = Pt(6)
                    for run in para.runs:
                        run.font.size = Pt(11)
                        run.font.name = "Georgia"

            doc.add_page_break()

        filepath = os.path.join(output_dir, f"{safe_title}.docx")
        doc.save(filepath)
        return filepath

    # ----- PDF -----
    def _export_pdf(
        self,
        title: str,
        author: str,
        chapters: list[dict],
        output_dir: str,
        safe_title: str,
    ) -> str:
        filepath = os.path.join(output_dir, f"{safe_title}.pdf")
        doc = SimpleDocTemplate(
            filepath,
            pagesize=letter,
            leftMargin=1 * inch,
            rightMargin=1 * inch,
            topMargin=1 * inch,
            bottomMargin=1 * inch,
        )

        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            "BookTitle",
            parent=styles["Title"],
            fontSize=28,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor="#1a1a1a",
        )
        author_style = ParagraphStyle(
            "BookAuthor",
            parent=styles["Normal"],
            fontSize=16,
            alignment=TA_CENTER,
            spaceAfter=40,
            textColor="#666666",
        )
        chapter_heading = ParagraphStyle(
            "ChapterHeading",
            parent=styles["Heading1"],
            fontSize=18,
            alignment=TA_CENTER,
            spaceBefore=30,
            spaceAfter=20,
        )
        body_style = ParagraphStyle(
            "BookBody",
            parent=styles["Normal"],
            fontSize=11,
            alignment=TA_JUSTIFY,
            firstLineIndent=36,
            spaceAfter=6,
            leading=16,
        )

        elements = []

        # Title page
        elements.append(Spacer(1, 3 * inch))
        elements.append(Paragraph(self._escape_xml(title), title_style))
        elements.append(Paragraph(f"by {self._escape_xml(author)}", author_style))
        elements.append(PageBreak())

        # Chapters
        for ch in chapters:
            elements.append(
                Paragraph(
                    f"Chapter {ch['number']}: {self._escape_xml(ch['title'])}",
                    chapter_heading,
                )
            )
            paragraphs = ch["text"].split("\n\n")
            for p_text in paragraphs:
                stripped = p_text.strip()
                if stripped:
                    elements.append(Paragraph(self._escape_xml(stripped), body_style))
            elements.append(PageBreak())

        doc.build(elements)
        return filepath

    @staticmethod
    def _escape_xml(text: str) -> str:
        """Escape special XML characters for reportlab."""
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
