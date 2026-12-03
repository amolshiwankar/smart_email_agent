import os
from typing import Literal

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from send_email import send_mail

load_dotenv()

class EmailState(BaseModel):
    question: str = ""
    mail_reason: str = ""
    recipient_name: str = ""
    recipient_email: str = ""
    subject: str = ""
    body: str = ""
    feedback: str = ""
    feedback_count: int = 0
    response: str = ""

class UserDetails(BaseModel):
    mail_reason: str = Field(description="Reason for sending the email")
    recipient_name: str = Field(default="", description="Recipient name, or empty string if not provided")
    recipient_email: str = Field(description="Recipient email address")

class DraftEmail(BaseModel):
    subject: str = Field(description="Email subject, concise and under 40 words")
    body: str = Field(description="Complete email body, including greeting and sign-off; maximum 200 words")

def build_graph():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file.")
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=0.2,
        api_key=api_key,
    )

    def retriever_node(state: EmailState) -> EmailState:
        extractor = llm.with_structured_output(UserDetails)
        details = extractor.invoke(
            "Extract the email purpose, recipient name, and recipient email address "
            "from the user's request. Do not invent an email address.\n"
            f"User request: {state.question}"
        )
        state.mail_reason = details.mail_reason.strip()
        state.recipient_name = details.recipient_name.strip()
        state.recipient_email = details.recipient_email.strip()
        if not state.mail_reason or not state.recipient_email:
            raise ValueError("Please include both the recipient's email address and the reason for the email.")
        return state

    def draft_node(state: EmailState) -> EmailState:
        drafter = llm.with_structured_output(DraftEmail)
        if state.feedback.strip():
            prompt = f"""
            Revise this email using the feedback. Preserve factual details and do not invent information.
            Recipient: {state.recipient_name} <{state.recipient_email}>
            Reason: {state.mail_reason}
            Current subject: {state.subject}
            Current body: {state.body}
            Feedback: {state.feedback}
            Return only the revised subject and body. Body maximum 200 words.
            """
        else:
            prompt = f"""
            Write a clear, professional email using these details.
            Recipient: {state.recipient_name} <{state.recipient_email}>
            Request/reason: {state.mail_reason}
            Return only the subject and email body, no commentary.
            Body maximum 200 words.
            """
        draft = drafter.invoke(prompt)
        state.subject = draft.subject
        state.body = draft.body
        return state

    def review_node(state: EmailState) -> EmailState:
        decision = interrupt({"message": "Approve this email or provide revision feedback."})
        if isinstance(decision, str) and decision.strip().lower() in {"yes", "approve", "send"}:
            state.feedback = ""
        else:
            state.feedback = str(decision).strip()
            state.feedback_count += 1
        return state

    def router(state: EmailState) -> Literal["draft", "send", "cancel"]:
        if not state.feedback.strip():
            return "send"
        if state.feedback_count >= 3:
            return "cancel"
        return "draft"

    def cancel_node(state: EmailState) -> EmailState:
        state.response = "Email not sent: maximum revision attempts reached."
        return state

    def send_node(state: EmailState) -> EmailState:
        state.response = send_mail(state.recipient_email, state.subject, state.body)
        return state

    workflow = StateGraph(EmailState)
    workflow.add_node("retriever", retriever_node)
    workflow.add_node("draft", draft_node)
    workflow.add_node("review_node", review_node)
    workflow.add_node("send", send_node)
    workflow.add_node("cancel", cancel_node)

    workflow.add_edge(START, "retriever")
    workflow.add_edge("retriever", "draft")
    workflow.add_edge("draft", "review_node")
    workflow.add_conditional_edges("review_node", router)
    workflow.add_edge("send", END)
    workflow.add_edge("cancel", END)

    return workflow.compile(checkpointer=InMemorySaver())
