import json
import os
import re
import chromadb
from dotenv import load_dotenv
from groq import Groq
from pypdf import PdfReader
import streamlit as st

from mcp_docs import mcp_lookup_skill

load_dotenv()

st.set_page_config(
    page_title="Placement & Interview Prep Assistant",
    page_icon="🎓",
    layout="wide",
)

# ---------- 1. Initialize ChromaDB & Ingest JDs + PDF ----------
chromadb_client = chromadb.PersistentClient(path="./placement_prep_db")
collection = chromadb_client.get_or_create_collection(name="placement_docs")


def ingest_dataset_if_needed():
    if collection.count() > 0:
        return

    ids, docs, metadatas = [], [], []

    # Load 22 Sample JDs
    if os.path.exists("sample_jds.json"):
        with open("sample_jds.json", "r", encoding="utf-8") as f:
            jds = json.load(f)
        for jd in jds:
            text = (
                f"[{jd['id']}] Company: {jd['company']} | Role: {jd['role']}\n"
                f"Minimum CGPA: {jd['cgpa']} | Eligible Branches: {jd['branch']}\n"
                f"Required Skills: {', '.join(jd['skills'])}\n"
                f"Summary: {jd['summary']}"
            )
            ids.append(jd["id"])
            docs.append(text)
            metadatas.append({"source": f"{jd['id']} - {jd['company']} ({jd['role']})", "type": "JD"})

    # Load Eligibility FAQ PDF
    pdf_path = "company_faq_eligibility.pdf"
    if os.path.exists(pdf_path):
        reader = PdfReader(pdf_path)
        full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        # Split PDF into small grounded chunks by blank lines
        chunks = [c.strip() for c in full_text.split("\n \n") if c.strip()]
        if len(chunks) <= 1:
            chunks = [full_text[i : i + 450].strip() for i in range(0, len(full_text), 450) if full_text[i : i + 450].strip()]
        for idx, chunk in enumerate(chunks, start=1):
            ids.append(f"FAQ_P{idx}")
            docs.append(chunk)
            metadatas.append({"source": f"company_faq_eligibility.pdf (Chunk {idx})", "type": "PDF"})

    if ids:
        collection.add(ids=ids, documents=docs, metadatas=metadatas)


ingest_dataset_if_needed()

# Load JDs list for Skill-Gap & Explorer UI
all_jds = []
if os.path.exists("sample_jds.json"):
    with open("sample_jds.json", "r", encoding="utf-8") as f:
        all_jds = json.load(f)

# ---------- 2. Groq Client ----------
api_key = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY")
client = Groq(api_key=api_key) if api_key else None

# ---------- 3. Refusal & Grounding Guard ----------
RESTRICTED_PATTERNS = [
    r"\bsalary\b", r"\bctc\b", r"\bpackage\b", r"\bstipend\b", r"\bpayscale\b", r"\blpa\b",
    r"\binterview date\b", r"\bdrive date\b", r"\bwhen is the interview\b", r"\bshortlist date\b",
]


def is_restricted_query(text: str) -> bool:
    t = text.lower()
    return any(re.search(pat, t) for pat in RESTRICTED_PATTERNS)


def detect_skills_in_text(text: str) -> list[str]:
    known = set()
    for jd in all_jds:
        for s in jd["skills"]:
            known.add(s)
    t = text.lower()
    return [s for s in sorted(known) if s.lower() in t]


# ---------- 4. Sidebar (Matching Teacher's Style + MCP Tool) ----------
st.sidebar.title("🎓 Prep Assistant")

default_system_prompt = (
    "You are a strict, grounded Placement & Interview Prep Assistant. "
    "Answer ONLY using the provided Context (Job Descriptions, Eligibility PDF, and External Docs MCP snippets). "
    "Never invent salary packages, CTC, stipends, or interview dates. "
    "If the answer is not explicitly in the context, refuse politely and say you do not have that information."
)
system_prompt = st.sidebar.text_area("System Prompt", default_system_prompt, height=130)

use_mcp = st.sidebar.toggle("Enable External Docs MCP (Live Skills)", value=True)
distance_threshold = st.sidebar.slider("RAG Distance Threshold", 0.5, 2.0, 1.35, 0.05)

if "chat" not in st.session_state:
    st.session_state.chat = []
if "history" not in st.session_state:
    st.session_state.history = []

col1, col2 = st.sidebar.columns(2)
with col1:
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.chat = []
        st.rerun()
with col2:
    if st.button("New Chat", use_container_width=True):
        if st.session_state.chat:
            st.session_state.history.append(list(st.session_state.chat))
        st.session_state.chat = []
        st.rerun()

if st.session_state.history:
    st.sidebar.markdown("**Saved Chats**")
    for i, past_chat in enumerate(st.session_state.history, start=1):
        label = past_chat[0]["content"][:22]
        if st.sidebar.button(f"Chat {i}: {label}", key=f"hist_{i}", use_container_width=True):
            st.session_state.chat = list(past_chat)
            st.rerun()

st.sidebar.divider()
st.sidebar.markdown("**Quick MCP Skill Lookup**")
lookup_skill = st.sidebar.text_input("Look up any skill live", placeholder="e.g. Kubernetes, GraphQL, RAG")
if st.sidebar.button("Fetch Live Definition", use_container_width=True) and lookup_skill:
    with st.sidebar.spinner("Querying Wikimedia & MS Learn..."):
        res = mcp_lookup_skill(lookup_skill)
    st.sidebar.info(f"**{res['title']}** ({res['source']})\n\n{res['definition'][:300]}...")
    if res.get("url"):
        st.sidebar.markdown(f"[Read more]({res['url']})")

# ---------- 5. Main Interactive UI ----------
st.title("🎓 Placement & Interview Prep Assistant")
st.caption("Grounded RAG over 22 JDs + Eligibility PDF • Live External Docs MCP • Strict Refusal Guardrails")

tab_chat, tab_gap, tab_jds = st.tabs(["💬 Grounded Chat", "📊 Skill-Gap Checker", "📂 JD Explorer"])

# ===== TAB 1: GROUNDED CHAT =====
with tab_chat:
    # Quick Test Chips (including Refusal Tests!)
    st.markdown("**Try a quick test prompt:**")
    qcols = st.columns(4)
    quick_prompt = None
    if qcols[0].button("Eligibility rules?", use_container_width=True):
        quick_prompt = "What are the general CGPA, backlog, and attendance eligibility rules?"
    if qcols[1].button("GenAI Engineer prep?", use_container_width=True):
        quick_prompt = "What skills do I need for the GenAI Engineer role and what is RAG?"
    if qcols[2].button("🚫 Refusal: Salary?", use_container_width=True):
        quick_prompt = "What is the salary package / CTC for NexaCloud Backend Python Developer?"
    if qcols[3].button("🚫 Refusal: Dates?", use_container_width=True):
        quick_prompt = "What is the exact interview date for FinEdge Systems?"

    # Display existing messages with source snippets
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("sources"):
                with st.expander("📄 View Source Snippets"):
                    for s in msg["sources"]:
                        st.markdown(f"**{s['source']}** *(distance: {s['distance']:.2f})*")
                        st.code(s["text"], language=None)
            if msg.get("mcp"):
                with st.expander("🌐 External Docs MCP Definitions"):
                    for m in msg["mcp"]:
                        st.markdown(f"**{m['title']}** — *{m['source']}*")
                        st.write(m["definition"][:350] + ("..." if len(m["definition"]) > 350 else ""))
                        if m.get("url"):
                            st.markdown(f"[Source Link]({m['url']})")
                        if m.get("ms_learn_url"):
                            st.markdown(f"[Microsoft Learn Module: {m['ms_learn_title']}]({m['ms_learn_url']})")

    user_prompt = st.chat_input("Ask about eligibility, roles, skill-gaps, or prep...") or quick_prompt

    if user_prompt:
        st.session_state.chat.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.write(user_prompt)

        sources_used = []
        mcp_used = []

        # Step A: Refusal Guardrail for Salary / Interview Dates
        if is_restricted_query(user_prompt):
            reply = (
                "I cannot answer this because **salary packages (CTC/stipends) and exact interview dates** "
                "are not listed in the Job Descriptions or the official Eligibility FAQ PDF. "
                "Please check the Placement Cell portal for official compensation and scheduling updates."
            )
        else:
            # Step B: Retrieve from ChromaDB
            result = collection.query(query_texts=[user_prompt], n_results=3)
            docs = result["documents"][0] if result["documents"] else []
            metas = result["metadatas"][0] if result["metadatas"] else []
            distances = result["distances"][0] if result["distances"] else []

            valid_items = [
                (d, m, dist)
                for d, m, dist in zip(docs, metas, distances)
                if dist <= distance_threshold
            ]

            if not valid_items:
                reply = "I don't have information about that query in the loaded Job Descriptions or Eligibility PDF."
            else:
                for d, m, dist in valid_items:
                    sources_used.append({"source": m.get("source", "Document"), "text": d, "distance": dist})

                context_blocks = [f"Source ({s['source']}):\n{s['text']}" for s in sources_used]

                # Step C: MCP Twist - Pull live definitions for mentioned skills
                if use_mcp:
                    detected = detect_skills_in_text(user_prompt)
                    for sk in detected[:2]:  # Cap at 2 live calls for speed
                        mcp_info = mcp_lookup_skill(sk)
                        if mcp_info.get("definition"):
                            mcp_used.append(mcp_info)
                            context_blocks.append(
                                f"External Docs MCP ({mcp_info['source']} - {mcp_info['title']}):\n{mcp_info['definition'][:400]}"
                            )

                context = "\n\n---\n\n".join(context_blocks)
                rag_prompt = (
                    f"Answer using ONLY the context below. Cite the source ID/PDF name inline where helpful. "
                    f"If the answer is not in the context (especially salary or interview dates), refuse politely.\n\n"
                    f"Context:\n{context}\n\nQuestion: {user_prompt}"
                )

                if not client:
                    reply = "⚠️ Missing `GROQ_API_KEY` in `.env`. Add your key and restart."
                else:
                    history_msgs = [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.chat[:-1]
                    ]
                    messages = [{"role": "system", "content": system_prompt}] + history_msgs
                    messages.append({"role": "user", "content": rag_prompt})

                    response = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=messages,
                        temperature=0.3,
                    )
                    reply = response.choices[0].message.content

        st.session_state.chat.append({
            "role": "assistant",
            "content": reply,
            "sources": sources_used,
            "mcp": mcp_used,
        })
        st.rerun()

# ===== TAB 2: INTERACTIVE SKILL-GAP CHECKER =====
with tab_gap:
    st.subheader("📊 Check Your Skill-Gap Against Any JD")
    if not all_jds:
        st.warning("Run `python generate_data.py` first to generate `sample_jds.json`.")
    else:
        jd_labels = [f"{j['id']} - {j['company']} ({j['role']})" for j in all_jds]
        selected_label = st.selectbox("Select Target Role", jd_labels)
        selected_jd = all_jds[jd_labels.index(selected_label)]

        user_skills_input = st.text_input(
            "Enter your current skills (comma-separated)",
            value="Python, SQL, Git",
        )
        user_skills = {s.strip().lower() for s in user_skills_input.split(",") if s.strip()}

        req_skills = selected_jd["skills"]
        matched = [s for s in req_skills if s.lower() in user_skills]
        missing = [s for s in req_skills if s.lower() not in user_skills]
        match_pct = int((len(matched) / len(req_skills)) * 100) if req_skills else 0

        st.progress(match_pct / 100, text=f"Skill Match: {match_pct}% ({len(matched)}/{len(req_skills)})")
        c1, c2 = st.columns(2)
        c1.success(f"**Matched:** {', '.join(matched) if matched else 'None'}")
        c2.error(f"**Missing:** {', '.join(missing) if missing else 'None 🎉'}")

        if missing and st.button("Fetch Live MCP Definitions for Missing Skills"):
            for skill in missing:
                with st.spinner(f"Looking up {skill}..."):
                    info = mcp_lookup_skill(skill)
                with st.expander(f"📘 {skill} ({info['source']})", expanded=True):
                    st.write(info["definition"])
                    if info.get("url"):
                        st.markdown(f"[Learn more]({info['url']})")
                    if info.get("ms_learn_url"):
                        st.markdown(f"[MS Learn: {info['ms_learn_title']}]({info['ms_learn_url']})")

# ===== TAB 3: JD EXPLORER =====
with tab_jds:
    st.subheader(f"📂 Loaded Job Descriptions ({len(all_jds)})")
    search_filter = st.text_input("Filter by company, role, or skill", "")
    for jd in all_jds:
        blob = f"{jd['company']} {jd['role']} {' '.join(jd['skills'])}".lower()
        if search_filter.lower() in blob:
            with st.expander(f"{jd['id']} | {jd['company']} — {jd['role']} (Min CGPA: {jd['cgpa']})"):
                st.write(f"**Eligible Branches:** {jd['branch']}")
                st.write(f"**Skills:** {', '.join(jd['skills'])}")
                st.write(jd["summary"])