"""Streamlit review and assisted publishing interface."""

import base64
from datetime import UTC, datetime
from html import escape
from pathlib import Path

import streamlit as st
from st_keyup import st_keyup

from trendpost.collectors.run import gather
from trendpost.config import Settings, load
from trendpost.package import generate, intent
from trendpost.publishing import publish
from trendpost.ranking.topics import rank
from trendpost.xtext.formatting import count, valid


def copy_button(label: str, value: str) -> None:
    encoded = base64.b64encode(value.encode()).decode()
    st.iframe(
        f"""<button style="font:600 14px system-ui;padding:8px 16px;cursor:pointer;background:#17232e;color:#effaff;border:1px solid #405464;border-radius:22px" onclick="copyValue(this)">{escape(label)}</button>
    <script>async function copyValue(b){{try{{let v=new TextDecoder().decode(Uint8Array.from(atob('{encoded}'),c=>c.charCodeAt(0)));await navigator.clipboard.writeText(v);b.textContent='Copied';}}catch(e){{b.textContent='Select the field above and copy manually';}}}}</script>""",
        height=50,
    )


def app() -> None:
    logo = str(Path(__file__).parent / "assets" / "logo.png")
    st.set_page_config(page_title="TrendPost | Trend studio", page_icon=logo, layout="wide")
    st.logo(logo, size="large")
    st.html((Path(__file__).parent / "assets" / "studio.css").read_text("utf8"))
    s = load()
    with st.sidebar:
        st.header("Studio settings")
        for field, options in {
            "region": ["IN", "US", "global"],
            "tone": ["informative", "witty", "professional", "Hinglish"],
            "language": ["English", "Hindi", "Hinglish"],
            "writer": ["template", "openai", "gemini", "anthropic", "ollama"],
            "image": ["card", "openai", "imagen", "local"],
        }.items():
            setattr(
                s,
                field,
                st.selectbox(field.title(), options, index=options.index(getattr(s, field))),
            )
        s.niches = [
            n.strip() for n in st.text_input("Niches", ", ".join(s.niches)).split(",") if n.strip()
        ]
        s.safe_mode = st.toggle("Safe mode", s.safe_mode)
        if s.writer == "template":
            st.caption(
                "Free headline templates. Select a writer for custom tone and translations. Hosted writers need a key in .env."
            )
    state = st.session_state
    signature = s.model_dump_json()
    if state.get("settings") != signature:
        state.update(settings=signature, topics=[], package=None)
    st.html(f"""<header class="tp-mast"><div class="tp-kicker">TRENDPOST / {escape(s.region.upper())}</div>
        <h1>Trend studio</h1><p>Discover the last 24 hours of public conversation. Draft a post for X.</p></header>""")
    if st.button("Fetch trends", type="primary", icon=":material/radar:"):
        state.package = None
        with st.spinner("Reading public feeds…"):
            items, warnings = gather(s)
            state.topics = rank(items, s, datetime.now(UTC))
        for warning in warnings:
            st.warning(warning)
        if not state.topics:
            st.info("No eligible items in the last 24 hours.")
    feed, composer = st.columns([1, 1.15], gap="large")
    with feed:
        st.subheader("Trend feed")
        if not state.topics:
            st.html(
                '<section class="tp-empty"><h3>No trends fetched yet</h3><p>Fetch trends to rank recent stories for your region and niches.</p></section>'
            )
        for i, topic in enumerate(state.topics, 1):
            lead = topic.items[0]
            sources = " · ".join(sorted({entry.source for entry in topic.items}))
            flag = " · Flagged" if topic.flagged else ""
            st.html(f"""<article class="tp-row {"lead" if i == 1 else ""}"><span class="tp-kicker">RANK {i:02d}</span>
                <span class="tp-metric">{topic.score:.1f} / 100</span><h3>{escape(lead.title)}</h3>
                <p>{escape(sources)}{flag}</p></article>""")
            with st.expander(f"Evidence and score · #{i}"):
                st.json(topic.parts)
                for entry in topic.items:
                    st.link_button(entry.source + " · " + entry.title, str(entry.url))
    with composer:
        st.subheader("Post composer")
        if not state.topics:
            st.html(
                '<section class="tp-empty"><h3>Your draft starts with a source</h3><p>After fetching trends, choose a story here to generate three drafts and a matching image.</p></section>'
            )
            return
        compose_topic(s)


def compose_topic(s: Settings) -> None:
    state = st.session_state
    idx = st.selectbox(
        "Choose a topic",
        range(len(state.topics)),
        format_func=lambda i: state.topics[i].items[0].title,
    )
    topic = state.topics[idx]
    if st.button("Generate post", type="primary", icon=":material/edit:"):
        with st.spinner("Preparing package…"):
            state.package = generate(topic, s)
    if not state.package:
        return
    folder, pkg = state.package
    if pkg.topic != topic:
        return
    st.subheader("Ready to post")
    if pkg.image_provider != s.image:
        st.info("Image service unavailable. A news card was generated.")
    which = st.radio(
        "Variant",
        range(3),
        index=pkg.recommended,
        format_func=lambda i: f"{i + 1}" + (" · Recommended" if i == pkg.recommended else ""),
        key=f"variant-{folder.name}",
        horizontal=True,
    )
    text = st_keyup(
        "Post text", value=pkg.variants[which], key=f"text-{folder.name}-{which}", debounce=100
    )
    st.caption(f"{count(text)} / 280 weighted characters")
    st.image(str(folder / pkg.image))
    desc = st.text_area("Alt text", pkg.alt_text, max_chars=419, key=f"alt-{folder.name}")
    st.link_button("Read source", pkg.source)
    copy_button("Copy text", text)
    copy_button("Copy alt text", desc)
    st.download_button(
        "Download image",
        (folder / pkg.image).read_bytes(),
        file_name="trendpost.jpg",
        mime="image/jpeg",
    )
    ready = valid(text) and bool(desc.strip()) and len(desc) < 420
    if ready:
        st.link_button("Open in X", intent(text), type="primary")
        st.caption(
            "Attach the downloaded image, paste the alt text into Add description, then click Post."
        )
        edited = pkg.model_copy(update={"text": text, "alt_text": desc})
        st.download_button(
            "Download edited package JSON",
            edited.model_dump_json(indent=2),
            file_name="package.json",
            mime="application/json",
        )
        if s.mode == "api" and st.button(
            "Publish through paid X API", disabled=(folder / "publish.json").exists()
        ):
            st.success("Published " + publish(folder, pkg, text, desc))
    else:
        st.warning(
            "Enter valid post text within 280 weighted characters and add an image description."
        )


if __name__ == "__main__":
    try:
        app()
    except (ValueError, KeyError, OSError, IndexError) as exc:
        st.error(str(exc))
