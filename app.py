"""
AI Book Generator & Publisher
Main Streamlit application - single-page app for generating and publishing books
using Gemini 3 Flash API.
"""

import streamlit as st
import os
import json
import uuid
import time
from datetime import datetime

from book_generator import BookGenerator
from metadata_generator import MetadataGenerator
from cover_generator import CoverGenerator
from file_exporter import FileExporter
from publisher import Publisher
from credentials_manager import CredentialsManager

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Book Generator & Publisher",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Custom CSS for dark premium aesthetic
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Global overrides */
    .stApp {
        background-color: #1a1a1a;
    }
    .main .block-container {
        padding-top: 2rem;
        max-width: 1100px;
    }
    h1, h2, h3 {
        color: #e0e0e0 !important;
    }
    /* Card style sections */
    .book-card {
        background: #2d2d2d;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        border: 1px solid #3a3a3a;
    }
    .status-success {
        color: #00c853;
        font-weight: 600;
    }
    .status-error {
        color: #ff5252;
        font-weight: 600;
    }
    .status-info {
        color: #4a9eff;
        font-weight: 600;
    }
    /* Progress bar accent */
    .stProgress > div > div > div > div {
        background-color: #4a9eff;
    }
    /* Button styling */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(74, 158, 255, 0.3);
    }
    div[data-testid="stExpander"] {
        background: #2d2d2d;
        border: 1px solid #3a3a3a;
        border-radius: 8px;
    }
    /* Accent divider */
    .accent-divider {
        height: 3px;
        background: linear-gradient(90deg, #4a9eff, transparent);
        border: none;
        margin: 2rem 0;
        border-radius: 2px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
DEFAULTS = {
    "book_id": None,
    "book_content": None,       # dict: {outline, chapters}
    "metadata": None,           # dict: {title, titles, blurb, keywords, categories}
    "generation_phase": "idle",  # idle | generating | complete | error
    "publishing_phase": "idle",  # idle | publishing | complete | error
    "abort_requested": False,
    "generation_log": [],
    "publish_log": [],
    "cover_paths": None,
    "export_paths": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------------------------------------------------------------------------
# Helper: validate API key
# ---------------------------------------------------------------------------
def get_api_key() -> str | None:
    key = os.environ.get("GEMINI_API_KEY") or st.session_state.get("gemini_api_key")
    return key if key else None


# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------
st.markdown("# AI Book Generator & Publisher")
st.markdown('<div class="accent-divider"></div>', unsafe_allow_html=True)

# API key input (if not in env)
if not os.environ.get("GEMINI_API_KEY"):
    with st.expander("Gemini API Key", expanded=not st.session_state.get("gemini_api_key")):
        key_input = st.text_input(
            "Enter your Gemini API key",
            type="password",
            key="api_key_input",
            help="Set GEMINI_API_KEY env variable or enter here.",
        )
        if key_input:
            st.session_state["gemini_api_key"] = key_input

# =========================================================================
# SECTION 1 – BOOK GENERATION PARAMETERS
# =========================================================================
st.markdown("## Book Parameters")

col1, col2 = st.columns(2)

with col1:
    genre = st.selectbox(
        "Genre",
        ["Thriller", "Sci-Fi", "Mystery", "Fantasy", "Horror", "Romance", "Business/Self-Help"],
        key="genre",
    )
    page_count = st.slider("Page count", 50, 150, 100, key="page_count")
    tone = st.selectbox(
        "Tone",
        ["Dark/Gritty", "Light/Humorous", "Serious/Professional", "Conversational"],
        key="tone",
    )

with col2:
    pov = st.selectbox(
        "Point of View",
        ["First Person", "Third Person Limited", "Third Person Omniscient"],
        key="pov",
    )
    author_name = st.text_input("Author pen name (required for publishing)", key="author_name")
    premise = st.text_area(
        "Book premise (optional, 500 char max)",
        max_chars=500,
        key="premise",
        height=100,
    )

# ---------------------------------------------------------------------------
# Generate / Abort buttons
# ---------------------------------------------------------------------------
gen_col1, gen_col2 = st.columns([1, 1])

with gen_col1:
    generate_clicked = st.button(
        "Generate Book",
        type="primary",
        disabled=st.session_state.generation_phase == "generating",
        use_container_width=True,
    )

with gen_col2:
    abort_clicked = st.button(
        "Abort Generation",
        disabled=st.session_state.generation_phase != "generating",
        use_container_width=True,
    )
    if abort_clicked:
        st.session_state.abort_requested = True

# ---------------------------------------------------------------------------
# Generation logic
# ---------------------------------------------------------------------------
if generate_clicked:
    api_key = get_api_key()
    if not api_key:
        st.error("Please provide a Gemini API key (environment variable or input above).")
    else:
        st.session_state.generation_phase = "generating"
        st.session_state.abort_requested = False
        st.session_state.book_id = uuid.uuid4().hex[:12]
        st.session_state.generation_log = []
        st.session_state.book_content = None
        st.session_state.metadata = None
        st.session_state.cover_paths = None
        st.session_state.export_paths = None

        book_dir = os.path.join("output", st.session_state.book_id)
        os.makedirs(book_dir, exist_ok=True)

        generator = BookGenerator(api_key)

        progress_bar = st.progress(0, text="Initializing...")
        status_area = st.empty()
        outline_area = st.empty()
        chapter_status = st.empty()

        try:
            # Phase 1: Outline
            status_area.markdown('<p class="status-info">Phase 1 — Generating detailed outline...</p>', unsafe_allow_html=True)
            progress_bar.progress(5, text="Generating outline...")
            st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] Generating outline")

            outline = generator.generate_outline(
                genre=genre,
                page_count=page_count,
                premise=premise or None,
                tone=tone,
                pov=pov,
            )

            if st.session_state.abort_requested:
                raise InterruptedError("Generation aborted by user.")

            st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] Outline complete — {len(outline['chapters'])} chapters")
            with outline_area.expander("Outline", expanded=True):
                st.markdown(f"**Working Title:** {outline.get('working_title', 'Untitled')}")
                for i, ch in enumerate(outline["chapters"], 1):
                    st.markdown(f"**Ch {i}: {ch['title']}** — {ch['summary']}")

            # Phase 2: Chapter generation
            status_area.markdown('<p class="status-info">Phase 2 — Writing chapters...</p>', unsafe_allow_html=True)
            total_chapters = len(outline["chapters"])
            chapters = []

            for idx, ch_outline in enumerate(outline["chapters"]):
                if st.session_state.abort_requested:
                    raise InterruptedError("Generation aborted by user.")

                pct = int(10 + (idx / total_chapters) * 70)
                progress_bar.progress(pct, text=f"Writing Chapter {idx + 1} of {total_chapters}...")
                chapter_status.markdown(f'<p class="status-info">Writing Chapter {idx + 1}: {ch_outline["title"]}</p>', unsafe_allow_html=True)
                st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] Writing Chapter {idx + 1}: {ch_outline['title']}")

                chapter_text = generator.generate_chapter(
                    chapter_number=idx + 1,
                    chapter_outline=ch_outline,
                    outline=outline,
                    genre=genre,
                    tone=tone,
                    pov=pov,
                )
                chapters.append({
                    "number": idx + 1,
                    "title": ch_outline["title"],
                    "text": chapter_text,
                })

            # Phase 3: Metadata
            progress_bar.progress(85, text="Generating metadata...")
            status_area.markdown('<p class="status-info">Phase 3 — Generating metadata...</p>', unsafe_allow_html=True)
            st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] Generating metadata")

            meta_gen = MetadataGenerator(api_key)
            metadata = meta_gen.generate_all(
                genre=genre,
                premise=premise or "",
                outline=outline,
                chapters=chapters,
            )
            st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] Metadata complete")

            # Store in session
            st.session_state.book_content = {
                "outline": outline,
                "chapters": chapters,
            }
            st.session_state.metadata = metadata
            st.session_state.generation_phase = "complete"
            progress_bar.progress(100, text="Generation complete!")
            status_area.markdown('<p class="status-success">Book generation complete!</p>', unsafe_allow_html=True)

        except InterruptedError:
            st.session_state.generation_phase = "idle"
            st.session_state.abort_requested = False
            progress_bar.progress(0, text="Aborted")
            status_area.markdown('<p class="status-error">Generation aborted.</p>', unsafe_allow_html=True)
        except Exception as e:
            st.session_state.generation_phase = "error"
            progress_bar.progress(0, text="Error")
            status_area.markdown(f'<p class="status-error">Error: {e}</p>', unsafe_allow_html=True)
            st.session_state.generation_log.append(f"[{datetime.now():%H:%M:%S}] ERROR: {e}")

# ---------------------------------------------------------------------------
# Generation log (collapsible)
# ---------------------------------------------------------------------------
if st.session_state.generation_log:
    with st.expander("Generation log"):
        for entry in st.session_state.generation_log:
            st.text(entry)

# =========================================================================
# SECTION 2 – PUBLISHING (shown only after generation)
# =========================================================================
if st.session_state.generation_phase == "complete" and st.session_state.metadata:
    st.markdown('<div class="accent-divider"></div>', unsafe_allow_html=True)
    st.markdown("## Publishing")

    meta = st.session_state.metadata

    # Editable metadata
    pub_col1, pub_col2 = st.columns(2)

    with pub_col1:
        # Title selection
        title_options = meta.get("titles", [meta.get("title", "Untitled")])
        if isinstance(title_options, str):
            title_options = [title_options]
        book_title = st.selectbox("Book title", title_options, key="book_title_select")
        custom_title = st.text_input("Or enter custom title", key="custom_title")
        final_title = custom_title if custom_title else book_title

        blurb = st.text_area(
            "Book description / blurb",
            value=meta.get("blurb", ""),
            height=180,
            key="book_blurb",
        )
        price = st.number_input("Price (USD)", min_value=0.99, max_value=99.99, value=2.99, step=0.50, key="book_price")

    with pub_col2:
        default_kw = meta.get("keywords", [])
        keywords = st.multiselect(
            "Keywords / tags",
            options=default_kw,
            default=default_kw[:10],
            key="book_keywords",
        )
        extra_kw = st.text_input("Add extra keywords (comma-separated)", key="extra_kw")
        if extra_kw:
            keywords += [k.strip() for k in extra_kw.split(",") if k.strip()]

        categories = meta.get("categories", ["Fiction > General"])
        primary_category = st.selectbox("Primary category", categories, key="primary_cat")

    # Platform selection
    st.markdown("### Publishing Platforms")
    plat_col1, plat_col2 = st.columns(2)

    with plat_col1:
        pub_kdp = st.checkbox("Amazon KDP", value=True, key="pub_kdp")
        pub_d2d = st.checkbox("Draft2Digital (Apple Books, Kobo, B&N)", key="pub_d2d")

    with plat_col2:
        pub_gplay = st.checkbox("Google Play Books", key="pub_gplay")
        pub_smash = st.checkbox("Smashwords", key="pub_smash")

    kdp_select = False
    if pub_kdp:
        kdp_select = st.checkbox("Enroll in KDP Select (Amazon exclusive 90 days)", key="kdp_select")

    # Credentials setup (expandable)
    creds_mgr = CredentialsManager()
    with st.expander("Platform Credentials"):
        st.caption("Credentials are encrypted and stored locally.")
        if pub_kdp:
            st.markdown("**Amazon KDP**")
            kdp_email = st.text_input("KDP Email", key="kdp_email")
            kdp_pass = st.text_input("KDP Password", type="password", key="kdp_pass")
            if kdp_email and kdp_pass:
                creds_mgr.save_credential("kdp", {"email": kdp_email, "password": kdp_pass})

        if pub_d2d:
            st.markdown("**Draft2Digital**")
            d2d_key = st.text_input("D2D API Key", type="password", key="d2d_key")
            if d2d_key:
                creds_mgr.save_credential("d2d", {"api_key": d2d_key})

        if pub_gplay:
            st.markdown("**Google Play Books**")
            gplay_account = st.text_input("Google account email", key="gplay_email")
            gplay_pass = st.text_input("Google account password", type="password", key="gplay_pass")
            if gplay_account and gplay_pass:
                creds_mgr.save_credential("gplay", {"email": gplay_account, "password": gplay_pass})

        if pub_smash:
            st.markdown("**Smashwords**")
            smash_email = st.text_input("Smashwords Email", key="smash_email")
            smash_pass = st.text_input("Smashwords Password", type="password", key="smash_pass")
            if smash_email and smash_pass:
                creds_mgr.save_credential("smashwords", {"email": smash_email, "password": smash_pass})

    # Publish button
    publish_clicked = st.button(
        "Generate Cover & Publish",
        type="primary",
        disabled=st.session_state.publishing_phase == "publishing",
        use_container_width=True,
    )

    if publish_clicked:
        if not author_name:
            st.error("Author pen name is required for publishing.")
        else:
            st.session_state.publishing_phase = "publishing"
            st.session_state.publish_log = []
            book_dir = os.path.join("output", st.session_state.book_id)
            os.makedirs(book_dir, exist_ok=True)

            pub_progress = st.progress(0, text="Starting publishing workflow...")
            pub_status = st.empty()

            try:
                # Step 1: Cover generation
                pub_progress.progress(5, text="Generating cover images...")
                pub_status.markdown('<p class="status-info">Generating cover images...</p>', unsafe_allow_html=True)
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Generating covers")

                cover_gen = CoverGenerator()
                cover_paths = cover_gen.generate_covers(
                    title=final_title,
                    author=author_name,
                    genre=genre,
                    output_dir=book_dir,
                )
                st.session_state.cover_paths = cover_paths
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Covers generated")

                # Step 2: File exports
                pub_progress.progress(20, text="Exporting book files...")
                pub_status.markdown('<p class="status-info">Exporting EPUB, DOCX, PDF...</p>', unsafe_allow_html=True)
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Exporting files")

                exporter = FileExporter()
                export_paths = exporter.export_all(
                    title=final_title,
                    author=author_name,
                    chapters=st.session_state.book_content["chapters"],
                    blurb=blurb,
                    keywords=keywords,
                    cover_path=cover_paths.get("kdp"),
                    output_dir=book_dir,
                )
                st.session_state.export_paths = export_paths
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Files exported: {list(export_paths.keys())}")

                # Step 3: Validate before publishing
                pub_progress.progress(35, text="Validating files...")
                pub_status.markdown('<p class="status-info">Validating book files...</p>', unsafe_allow_html=True)

                total_words = sum(len(ch["text"].split()) for ch in st.session_state.book_content["chapters"])
                if total_words < 10000:
                    st.warning(f"Book is only {total_words:,} words. Most platforms require 10,000+ words. Proceeding anyway.")
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Validation: {total_words:,} words")

                # Save metadata json
                meta_path = os.path.join(book_dir, "metadata.json")
                with open(meta_path, "w") as f:
                    json.dump({
                        "title": final_title,
                        "author": author_name,
                        "genre": genre,
                        "blurb": blurb,
                        "keywords": keywords,
                        "category": primary_category,
                        "price": price,
                        "word_count": total_words,
                        "generated_at": datetime.now().isoformat(),
                    }, f, indent=2)

                # Step 4: Publish to selected platforms
                publisher = Publisher(creds_mgr)
                selected = []
                if pub_kdp:
                    selected.append("kdp")
                if pub_d2d:
                    selected.append("d2d")
                if pub_gplay:
                    selected.append("gplay")
                if pub_smash:
                    selected.append("smashwords")

                results = {}
                for i, platform in enumerate(selected):
                    pct = int(40 + (i / max(len(selected), 1)) * 50)
                    pub_progress.progress(pct, text=f"Publishing to {platform.upper()}...")
                    pub_status.markdown(f'<p class="status-info">Uploading to {platform.upper()}...</p>', unsafe_allow_html=True)
                    st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] Publishing to {platform}")

                    result = publisher.publish(
                        platform=platform,
                        title=final_title,
                        author=author_name,
                        blurb=blurb,
                        keywords=keywords,
                        category=primary_category,
                        price=price,
                        epub_path=export_paths.get("epub"),
                        cover_path=cover_paths.get({"kdp": "kdp", "d2d": "d2d", "gplay": "kdp", "smashwords": "d2d"}.get(platform, "kdp")),
                        kdp_select=kdp_select if platform == "kdp" else False,
                    )
                    results[platform] = result
                    status_icon = "status-success" if result.get("success") else "status-error"
                    st.session_state.publish_log.append(
                        f"[{datetime.now():%H:%M:%S}] {platform}: {'OK' if result.get('success') else result.get('error', 'Failed')}"
                    )

                # Save publish log
                log_path = os.path.join(book_dir, "publish_log.txt")
                with open(log_path, "w") as f:
                    f.write("\n".join(st.session_state.publish_log))

                # Final summary
                pub_progress.progress(100, text="Publishing workflow complete!")
                pub_status.markdown('<p class="status-success">Publishing workflow complete!</p>', unsafe_allow_html=True)
                st.session_state.publishing_phase = "complete"

                # Summary card
                st.markdown("### Publishing Summary")
                for platform, result in results.items():
                    if result.get("success"):
                        st.success(f"**{platform.upper()}**: Submitted successfully. {result.get('message', '')}")
                    else:
                        st.error(f"**{platform.upper()}**: {result.get('error', 'Unknown error')}")

                st.markdown("### Expected Review Times")
                review_times = {
                    "kdp": "24-72 hours",
                    "d2d": "1-3 business days",
                    "gplay": "2-5 business days",
                    "smashwords": "1-2 business days",
                }
                for p in selected:
                    st.info(f"**{p.upper()}**: ~{review_times.get(p, 'Unknown')}")

                # Earnings estimate
                royalty_rate = 0.70 if price >= 2.99 else 0.35
                st.markdown(f"### Estimated Earnings Per Sale")
                st.markdown(f"At **${price:.2f}** with ~{royalty_rate*100:.0f}% royalty: **${price * royalty_rate:.2f}** per sale")

            except Exception as e:
                st.session_state.publishing_phase = "error"
                pub_progress.progress(0, text="Error")
                pub_status.markdown(f'<p class="status-error">Error: {e}</p>', unsafe_allow_html=True)
                st.session_state.publish_log.append(f"[{datetime.now():%H:%M:%S}] ERROR: {e}")

    # Publish log
    if st.session_state.publish_log:
        with st.expander("Publishing log"):
            for entry in st.session_state.publish_log:
                st.text(entry)

# =========================================================================
# SECTION 3 – DOWNLOADS (shown after exports exist)
# =========================================================================
if st.session_state.export_paths:
    st.markdown('<div class="accent-divider"></div>', unsafe_allow_html=True)
    st.markdown("## Downloads")

    dl_col1, dl_col2, dl_col3 = st.columns(3)
    for col, (fmt, label) in zip(
        [dl_col1, dl_col2, dl_col3],
        [("epub", "EPUB"), ("docx", "Word (DOCX)"), ("pdf", "PDF")],
    ):
        path = st.session_state.export_paths.get(fmt)
        if path and os.path.exists(path):
            with col:
                with open(path, "rb") as f:
                    st.download_button(
                        f"Download {label}",
                        data=f.read(),
                        file_name=os.path.basename(path),
                        use_container_width=True,
                    )

    # Cover preview
    if st.session_state.cover_paths:
        st.markdown("### Cover Preview")
        cov_cols = st.columns(3)
        for col, (key, label) in zip(
            cov_cols,
            [("kdp", "KDP (2560x1600)"), ("d2d", "D2D (1600x2400)"), ("thumbnail", "Thumbnail (512x800)")],
        ):
            path = st.session_state.cover_paths.get(key)
            if path and os.path.exists(path):
                with col:
                    st.image(path, caption=label, use_container_width=True)

# Footer
st.markdown('<div class="accent-divider"></div>', unsafe_allow_html=True)
st.caption("AI Book Generator & Publisher — Powered by Gemini 3 Flash")
