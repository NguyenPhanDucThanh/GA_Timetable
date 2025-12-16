import streamlit as st

def inject_css():
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
        h1, h2, h3 { letter-spacing: -0.02em; }
        .card {
          border: 1px solid rgba(255,255,255,0.08);
          border-radius: 16px;
          padding: 16px;
          background: rgba(255,255,255,0.03);
        }
        .muted { color: rgba(255,255,255,0.70); }
        .pill {
          display: inline-block;
          padding: 4px 10px;
          border-radius: 999px;
          background: rgba(255,255,255,0.06);
          border: 1px solid rgba(255,255,255,0.10);
          margin-right: 6px;
          font-size: 0.85rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
