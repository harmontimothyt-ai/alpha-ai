# ALPHA AI - Super App v2.6
# Matches: ALPHAX Company Master Document v2.4 Corrected
# Company: ALPHAX | CEO & Founder: Timothy T. Harmon
# Document Version: 2.4 | Software Version: 2.6 | Date: Nov 25, 2026
# STATUS: Prototype. Demo sign-in, biometrics, and Alpha Cloud are NOT production security/storage.
# Stabilized scope: Alpha Business prototype. Other fields are clearly marked experimental.

import random
import re
from typing import Optional, Tuple

import requests
import streamlit as st

APP_VERSION = "2.6"
DOC_VERSION = "2.4"
APP_NAME = "ALPHA AI"

GEMINI_MODEL = "gemini-2.5-flash"
OPENAI_MODEL = "gpt-4o-mini"
RELAY_URL = "https://relay.fast/v1/chat/completions"
TAVILY_URL = "https://api.tavily.com/search"

st.set_page_config(
    page_title="ALPHA AI - Super App v2.6",
    page_icon="🅰️",
    layout="centered",
)

# ---------- SECRETS ----------
# Add these to .streamlit/secrets.toml. Missing keys do not crash the app.
def get_secret(name: str) -> str:
    try:
        value = st.secrets.get(name, "")
        return str(value).strip() if value else ""
    except Exception:
        return ""

RELAY_KEY = get_secret("RELAY_FAST_API_KEY")
GEMINI_KEY = get_secret("GEMINI_API_KEY")
OPENAI_KEY = get_secret("OPENAI_API_KEY")
TAVILY_KEY = get_secret("TAVILY_API_KEY")

# ---------- SESSION STATE ----------
DEFAULTS = {
    "logged_in": False,
    "user_name": "",
    "user_method": "",
    "biometric_done": False,
    "demo_otp": "",
    "current_field": "Home",
    "my_files": [],
    "generated_text": "",
    "generated_field": "",
    "generated_service": "",
    "generated_topic": "",
    "generated_sources": [],
    "generated_engine": "",
    "generated_search_status": "Web search not used",
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------- SAFE API HELPERS ----------
def call_relay(prompt: str, model: str) -> Tuple[Optional[str], str]:
    """Call Relay.fast using its OpenAI-compatible chat-completions endpoint."""
    if not RELAY_KEY:
        return None, "Relay API key is not configured"
    try:
        response = requests.post(
            RELAY_URL,
            headers={
                "Authorization": f"Bearer {RELAY_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1200,
                "temperature": 0.7,
            },
            timeout=35,
        )
        if response.status_code != 200:
            return None, f"Relay request failed (HTTP {response.status_code})"
        payload = response.json()
        content = payload.get("choices", [{}])[0].get("message", {}).get("content")
        if not content or not str(content).strip():
            return None, "Relay returned an empty response"
        return str(content).strip(), f"{model} through Relay.fast"
    except requests.RequestException:
        return None, "Relay connection failed"
    except (ValueError, KeyError, IndexError, TypeError):
        return None, "Relay returned an unexpected response"


def call_gemini_direct(prompt: str) -> Tuple[Optional[str], str]:
    if not GEMINI_KEY:
        return None, "Gemini API key is not configured"
    try:
        from google import genai

        client = genai.Client(api_key=GEMINI_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        text = getattr(response, "text", None)
        if not text or not text.strip():
            return None, "Gemini returned an empty response"
        return text.strip(), f"{GEMINI_MODEL} direct"
    except Exception:
        return None, "Gemini direct request failed"


def call_openai_direct(prompt: str) -> Tuple[Optional[str], str]:
    if not OPENAI_KEY:
        return None, "OpenAI API key is not configured"
    try:
        from openai import OpenAI

        client = OpenAI(api_key=OPENAI_KEY, timeout=35)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1200,
        )
        text = response.choices[0].message.content
        if not text or not text.strip():
            return None, "OpenAI returned an empty response"
        return text.strip(), f"{OPENAI_MODEL} direct"
    except Exception:
        return None, "OpenAI direct request failed"


def call_provider(provider: str, prompt: str) -> Tuple[Optional[str], str]:
    """Try Relay first, then the matching provider's direct API."""
    if provider == "Gemini":
        text, status = call_relay(prompt, GEMINI_MODEL)
        if text:
            return text, status
        text, direct_status = call_gemini_direct(prompt)
        return text, direct_status if text else f"Gemini unavailable. {status}; {direct_status}"

    text, status = call_relay(prompt, OPENAI_MODEL)
    if text:
        return text, status
    text, direct_status = call_openai_direct(prompt)
    return text, direct_status if text else f"OpenAI unavailable. {status}; {direct_status}"


# ---------- TAVILY: SMART BUSINESS IDEAS ONLY ----------
def tavily_search(query: str):
    if not TAVILY_KEY:
        return [], "Web search unavailable: Tavily key is not configured"
    try:
        response = requests.post(
            TAVILY_URL,
            json={
                "api_key": TAVILY_KEY,
                "query": query,
                "max_results": 5,
                "search_depth": "basic",
            },
            timeout=25,
        )
        if response.status_code != 200:
            return [], f"Web search failed (HTTP {response.status_code})"
        results = response.json().get("results", [])
        safe_results = []
        for item in results:
            title = str(item.get("title", "Untitled source"))[:250]
            content = str(item.get("content", ""))[:600]
            url = str(item.get("url", ""))
            safe_results.append({"title": title, "content": content, "url": url})
        return safe_results, f"Search returned {len(safe_results)} source(s)"
    except requests.RequestException:
        return [], "Web search connection failed"
    except (ValueError, TypeError):
        return [], "Web search returned an unexpected response"


# ---------- FREE MODE: LOCAL TEMPLATES ONLY ----------
# Free Mode does not call Relay, Gemini, OpenAI, or Tavily.
def free_business_template(
    business_name: str,
    product: str,
    target: str,
    tone: str,
    details: str,
    service: str,
) -> str:
    name = business_name.strip() or "[Business name]"
    item = product.strip() or "[Product or service]"
    audience = target.strip() or "[Target customers]"
    extra = details.strip() or "No additional details supplied."
    style = tone.strip() or "Clear and professional"

    if service == "Advertisement":
        return (
            f"ALPHA AI Business | Advertisement\\n\\n"
            f"Business: {name}\\nProduct/Service: {item}\\n"
            f"Target customers: {audience}\\nTone: {style}\\n\\n"
            f"AD DRAFT\\n"
            f"{name} presents {item}.\\n"
            f"Designed for: {audience}.\\n"
            f"Details: {extra}\\n\\n"
            "Contact, price, delivery, and guarantees were not added because "
            "they were not confirmed in your input. Edit this draft before publishing."
        )
    if service == "Product Description":
        return (
            f"ALPHA AI Business | Product Description\\n\\n"
            f"Product/service: {item}\\nBusiness: {name}\\n"
            f"Target customers: {audience}\\n\\n"
            f"Description draft: {item}, offered by {name}, for {audience}.\\n"
            f"Additional information: {extra}\\n\\n"
            "Add verified features, size, materials, availability, and price before publishing."
        )
    if service == "Customer Response":
        return (
            f"ALPHA AI Business | Customer Response\\n\\n"
            f"Business: {name}\\nCustomer topic: {item}\\n\\n"
            "Suggested response:\\n"
            "Hello, thank you for contacting us. We appreciate your interest. "
            "Please share the details of what you need so we can assist you accurately.\\n\\n"
            f"Business details supplied: {extra}\\n"
            "Do not promise availability, prices, or delivery until confirmed."
        )
    if service == "Social Media Post":
        return (
            f"ALPHA AI Business | Social Media Post\\n\\n"
            f"{name} is sharing information about {item}.\\n"
            f"For: {audience}.\\n"
            f"More details: {extra}\\n\\n"
            "Contact and purchase instructions can be added after you verify them."
        )
    return (
        f"ALPHA AI Business | Business Ideas\\n\\n"
        f"Business: {name}\\nArea of interest: {item}\\n"
        f"Target customers: {audience}\\nDetails: {extra}\\n\\n"
        "Idea framework:\\n"
        "1. Identify a customer problem.\\n"
        "2. Interview potential customers before investing.\\n"
        "3. Estimate startup costs and operating costs.\\n"
        "4. Test with a small pilot.\\n"
        "5. Verify local demand, permits, prices, and competition.\\n\\n"
        "This is a planning template, not verified market research."
    )


def free_general_template(field: str, service: str, topic: str, details: str) -> str:
    extra = details.strip() or "No additional details supplied."
    if field == "Education":
        return (
            f"ALPHA AI Edu | {service}\\nQuestion: {topic}\\nDetails: {extra}\\n\\n"
            "Study approach:\\n1. Identify what the question asks.\\n"
            "2. Write the relevant definition, rule, or formula.\\n"
            "3. Work through an example.\\n4. Check the result and units.\\n"
            "This local template is not a completed subject-specific solution."
        )
    if field == "Farm":
        return (
            f"ALPHA AI Farm | {service}\\nTopic: {topic}\\nDetails: {extra}\\n\\n"
            "General planning note: Check local agricultural guidance, soil and weather "
            "conditions, and seek advice from a qualified agricultural extension worker. "
            "This template does not diagnose crop disease or provide live weather or market prices."
        )
    if field == "Health":
        return (
            f"ALPHA AI Health | {service}\\nTopic: {topic}\\nDetails: {extra}\\n\\n"
            "General health education only, not a diagnosis or treatment plan. "
            "For personal symptoms or medicine decisions, contact a qualified health professional. "
            "Seek urgent local medical help for severe or rapidly worsening symptoms."
        )
    if field == "Money":
        return (
            f"ALPHA AI Money | {service}\\nTopic: {topic}\\nDetails: {extra}\\n\\n"
            "Basic calculation: Profit = Revenue - Total costs.\\n"
            "List actual sales revenue and all relevant costs before calculating. "
            "No price, profit, tax result, or savings percentage is assumed here."
        )
    if field == "Law":
        return (
            f"ALPHA AI Law | {service}\\nTopic: {topic}\\nDetails: {extra}\\n\\n"
            "General information only, not legal advice. Laws depend on jurisdiction "
            "and facts. Confirm important matters with a qualified Liberian lawyer."
        )
    if field == "Translate":
        return (
            f"ALPHA AI Translate | {service}\\nText: {topic}\\nDetails: {extra}\\n\\n"
            "Free Mode does not provide verified translation. Use Smart AI Mode for a draft "
            "and ask a fluent speaker to verify important translations."
        )
    if field == "Faith":
        return (
            f"ALPHA AI Faith | {service}\\nTopic: {topic}\\nDetails: {extra}\\n\\n"
            "Prayer draft: Heavenly Father, grant wisdom, patience, and guidance as I "
            "consider this matter. Help me act with truth, love, and responsibility. "
            "In Jesus' name, Amen.\\n\\n"
            "ALPHAX: In The Beginning, God Created. We Continue."
        )
    return f"ALPHA AI | {field} | {service}\\nTopic: {topic}\\nDetails: {extra}"


# ---------- SMART MODE ROUTER ----------
def generate_ai(field, service, prompt, mode, use_web, is_complex, business_data=None):
    sources = []
    search_status = "Web search not used"

    if mode == "Free Mode":
        if field == "Business":
            data = business_data or {}
            return (
                free_business_template(
                    data.get("business_name", ""),
                    data.get("product", prompt),
                    data.get("target", ""),
                    data.get("tone", ""),
                    data.get("details", ""),
                    service,
                ),
                "Free Mode (local template)",
                sources,
                "Web search disabled in Free Mode",
            )
        return (
            free_general_template(field, service, prompt, ""),
            "Free Mode (local template)",
            sources,
            "Web search disabled in Free Mode",
        )

    # Web search is deliberately limited to Business Ideas in Smart Mode.
    allow_web = (
        use_web
        and field == "Business"
        and service in ("Business Ideas", "Business Idea Assistant")
    )
    web_context = ""
    if allow_web:
        sources, search_status = tavily_search(prompt)
        if sources:
            web_context = "\n\nResearch snippets (verify before relying on them):\n"
            web_context += "\n".join(
                f"- {item['title']}: {item['content']}" for item in sources
            )
    elif use_web:
        search_status = "Web search is only available for Business Ideas in Smart AI Mode"

    full_prompt = f"""
You are ALPHA AI, a helpful assistant serving users in Liberia.
Field: {field}
Service: {service}
User request: {prompt}
{web_context}

Rules:
- Use clear, simple English and practical explanations.
- Do not invent prices, phone numbers, addresses, availability, guarantees, or business facts.
- Clearly distinguish verified information, estimates, and suggestions.
- If research snippets are provided, do not treat them as automatically trustworthy.
- For health, law, and money topics, provide general information and appropriate professional boundaries.
- For translations, state uncertainty and recommend fluent-speaker verification when needed.
- Do not claim that a feature or action was completed unless it actually was.
"""

    if is_complex:
        gemini_text, gemini_status = call_provider("Gemini", full_prompt)
        openai_text, openai_status = call_provider("OpenAI", full_prompt)
        if gemini_text and openai_text:
            combined = (
                "--- GEMINI RESPONSE ---\n"
                f"{gemini_text}\n\n"
                "--- OPENAI RESPONSE ---\n"
                f"{openai_text}\n\n"
                "--- REVIEW NOTE ---\n"
                "Compare the responses and verify factual claims before acting."
            )
            return combined, f"Gemini + OpenAI comparison", sources, search_status
        if gemini_text:
            return gemini_text, gemini_status, sources, search_status
        if openai_text:
            return openai_text, openai_status, sources, search_status
        return (
            "Both AI providers are unavailable. Check your API configuration or use Free Mode.",
            "Offline",
            sources,
            search_status,
        )

    # Business Ideas prefers OpenAI. Other services prefer Gemini.
    first_provider = "OpenAI" if service in (
        "Business Ideas", "Business Idea Assistant"
    ) else "Gemini"
    second_provider = "Gemini" if first_provider == "OpenAI" else "OpenAI"

    text, status = call_provider(first_provider, full_prompt)
    if text:
        return text, status, sources, search_status

    text, status = call_provider(second_provider, full_prompt)
    if text:
        return text, status, sources, search_status

    return (
        "ALPHA AI could not connect to an AI provider. Check API keys and model access, or use Free Mode.",
        "Offline",
        sources,
        search_status,
    )


# ---------- HEADER ----------
st.markdown(f"# 🅰️ {APP_NAME}")
st.caption(
    f"Your Liberian Super App | ALPHAX | Software v{APP_VERSION} | "
    f"Document v{DOC_VERSION} | One App. One Login. Many Fields."
)
st.warning(
    "PROTOTYPE v2.6. Demo sign-in, biometrics, and Alpha Cloud are simulations. "
    "Do not use this prototype to protect sensitive personal data."
)
st.divider()

# ---------- DEMO SIGN-IN ----------
if not st.session_state.logged_in:
    st.subheader("Welcome to ALPHA AI")
    st.info("Demo sign-in only. No real Google, Facebook, SMS, or email verification occurs.")

    tab_google, tab_facebook, tab_phone, tab_email = st.tabs(
        ["Google Demo", "Facebook Demo", "Phone Demo", "Email Demo"]
    )

    with tab_google:
        google_name = st.text_input("Your name", key="google_demo_name")
        if st.button("Continue with Google Demo", use_container_width=True):
            if google_name.strip():
                st.session_state.user_name = google_name.strip()
                st.session_state.user_method = "Google Demo"
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.warning("Enter your name to continue.")

    with tab_facebook:
        facebook_name = st.text_input("Your name", key="facebook_demo_name")
        if st.button("Continue with Facebook Demo", use_container_width=True):
            if facebook_name.strip():
                st.session_state.user_name = facebook_name.strip()
                st.session_state.user_method = "Facebook Demo"
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.warning("Enter your name to continue.")

    with tab_phone:
        phone = st.text_input("Phone number (demo only)", placeholder="0770 123 456")
        if st.button("Create Demo OTP", use_container_width=True):
            st.session_state.demo_otp = str(random.randint(100000, 999999))
            st.warning(
                f"DEMO OTP: {st.session_state.demo_otp}. This code is displayed in the app, "
                "not sent by SMS, and is not real security."
            )
        entered_code = st.text_input("Enter demo code")
        if st.button("Verify Demo Code", use_container_width=True):
            if entered_code and entered_code == st.session_state.demo_otp:
                st.session_state.user_name = f"Phone demo user {phone.strip() or ''}".strip()
                st.session_state.user_method = "Phone Demo"
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Code does not match. Generate a demo code first.")

    with tab_email:
        email_name = st.text_input("Full name", key="email_demo_name")
        email_address = st.text_input("Email address", key="email_demo_address")
        demo_password = st.text_input(
            "Password (demo only, never stored)", type="password", key="email_demo_password"
        )
        
        st.caption("The password is not authenticated or saved by this prototype.")
        if st.button("Create Email Demo Account", use_container_width=True):
            valid_email = bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_address.strip()))
            if email_name.strip() and valid_email and len(demo_password) >= 6:
                st.session_state.user_name = email_name.strip()
                st.session_state.user_method = "Email Demo"
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Please enter a valid name, email address, and password of at least 6 characters.")
