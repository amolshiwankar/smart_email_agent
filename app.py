import uuid
import streamlit as st
from langgraph.types import Command

from agent import build_graph

st.set_page_config(page_title="AI Email Assistant", page_icon="✉️", layout="centered")
st.title("✉️ AI Email Assistant")
st.caption("Draft an email with AI, review it, and approve before sending.")

@st.cache_resource
def get_graph():
    return build_graph()

graph = get_graph()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "email_pending" not in st.session_state:
    st.session_state.email_pending = False
if "email_result" not in st.session_state:
    st.session_state.email_result = ""

config = {"configurable": {"thread_id": st.session_state.thread_id}}

def current_snapshot():
    return graph.get_state(config)

def show_draft(values):
    st.subheader("Email draft")
    st.text_input("Recipient name", value=values.get("recipient_name", ""), disabled=True)
    st.text_input("Recipient email", value=values.get("recipient_email", ""), disabled=True)
    st.text_input("Subject", value=values.get("subject", ""), disabled=True)
    st.text_area("Email body", value=values.get("body", ""), height=260, disabled=True)

if st.session_state.email_result:
    st.success(st.session_state.email_result)
    if st.button("Write another email"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.email_pending = False
        st.session_state.email_result = ""
        st.rerun()

elif not st.session_state.email_pending:
    with st.form("email_request"):
        query = st.text_area(
            "What email would you like to send?",
            placeholder="Example: Write an email to Priya at priya@example.com requesting leave for 2 days due to a family function.",
            height=130,
        )
        submitted = st.form_submit_button("Generate email draft", type="primary")

    if submitted:
        if not query.strip():
            st.warning("Please describe the email you want to write.")
        else:
            try:
                with st.spinner("Extracting details and drafting your email..."):
                    graph.invoke({"question": query}, config=config)
                snapshot = current_snapshot()
                if snapshot.values.get("recipient_email") and snapshot.values.get("mail_reason"):
                    st.session_state.email_pending = True
                    st.rerun()
                else:
                    st.error("I couldn't extract the recipient email or email purpose. Please include both in your request and try again.")
            except Exception as exc:
                st.error(f"Could not generate the email: {exc}")
                st.info("Check your GROQ_API_KEY and model configuration in the .env file.")

if st.session_state.email_pending and not st.session_state.email_result:
    snapshot = current_snapshot()
    values = snapshot.values or {}
    show_draft(values)
    st.warning("Review the draft. The email will only be sent after you explicitly approve it.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Approve & send email", type="primary", use_container_width=True):
            try:
                with st.spinner("Sending email..."):
                    result = graph.invoke(Command(resume="yes"), config=config)
                st.session_state.email_result = result.get("response", "Email workflow completed.")
                st.session_state.email_pending = False
                st.rerun()
            except Exception as exc:
                st.error(f"Email could not be sent: {exc}")
    with col2:
        if st.button("Cancel this email", use_container_width=True):
            st.session_state.email_pending = False
            st.session_state.email_result = "Email cancelled. Nothing was sent."
            st.rerun()

    feedback = st.text_area(
        "Or provide feedback to revise the draft",
        placeholder="Example: Make it more polite, mention that I will return on Monday...",
        key="draft_feedback",
    )
    if st.button("Revise draft"):
        if not feedback.strip():
            st.warning("Please enter feedback before requesting a revision.")
        else:
            try:
                with st.spinner("Revising the email..."):
                    graph.invoke(Command(resume=feedback.strip()), config=config)
                st.rerun()
            except Exception as exc:
                st.error(f"Could not revise the draft: {exc}")
