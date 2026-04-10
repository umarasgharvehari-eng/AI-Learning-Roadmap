import os
import re
import json
import streamlit as st
from groq import Groq


# -----------------------------
# App Config
# -----------------------------
st.set_page_config(
    page_title="AI Learning Roadmap Generator",
    page_icon="🧠",
    layout="centered",
)

st.title("🧠 AI Learning Roadmap Generator")
st.caption("Generate a personalized roadmap for any domain using Groq + Streamlit")


# -----------------------------
# Secrets / API Key
# -----------------------------
def get_api_key() -> str | None:
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


api_key = get_api_key()


# -----------------------------
# Helpers
# -----------------------------
def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def validate_inputs(domain: str, level: str, duration_value: int, duration_unit: str, weekly_hours: int):
    errors = []

    if not domain or len(domain.strip()) < 2:
        errors.append("Please enter a valid domain or field.")

    if level not in ["Beginner", "Intermediate", "Advanced"]:
        errors.append("Please choose a valid skill level.")

    if duration_value <= 0:
        errors.append("Duration must be greater than 0.")

    if duration_unit not in ["Days", "Weeks", "Months"]:
        errors.append("Please choose a valid duration unit.")

    if weekly_hours <= 0:
        errors.append("Weekly study hours must be greater than 0.")

    return errors


def build_user_context(domain: str, level: str, duration_value: int, duration_unit: str, weekly_hours: int, goal: str, preferences: str) -> dict:
    return {
        "domain": clean_text(domain),
        "level": level,
        "duration_value": duration_value,
        "duration_unit": duration_unit,
        "weekly_hours": weekly_hours,
        "goal": clean_text(goal) if goal else "No specific goal provided",
        "preferences": clean_text(preferences) if preferences else "No special preferences provided",
    }


def build_prompt(ctx: dict) -> str:
    return f"""
You are an expert learning strategist, curriculum designer, and mentor.

Your task is to create a highly practical, realistic, and personalized learning roadmap.

USER PROFILE:
- Domain/Field: {ctx["domain"]}
- Current Skill Level: {ctx["level"]}
- Learning Duration: {ctx["duration_value"]} {ctx["duration_unit"]}
- Weekly Study Time: {ctx["weekly_hours"]} hours/week
- Goal: {ctx["goal"]}
- Preferences: {ctx["preferences"]}

IMPORTANT INSTRUCTIONS:
1. Tailor the roadmap to the user's current level.
2. Make the roadmap realistic for the given duration and weekly hours.
3. Start from fundamentals if the user is a beginner.
4. Emphasize practical work, projects, and milestones.
5. Avoid generic advice.
6. Give a structured roadmap in clean markdown.
7. Include concrete tools, concepts, and project ideas.
8. Do not overload the roadmap with too many topics.
9. Prioritize the most important topics first.
10. Make the output polished and easy to read in Streamlit.

OUTPUT FORMAT (STRICTLY FOLLOW THIS):

# Personalized Learning Roadmap

## 1. Goal Summary
- Briefly explain what the learner can realistically achieve.

## 2. Learning Strategy
- Explain how they should approach learning based on their level and time.

## 3. Core Topics to Learn
- List the most important topics in order.

## 4. Phase-by-Phase Roadmap
For each phase include:
- Phase title
- Duration
- What to learn
- Hands-on practice
- Milestone

## 5. Weekly Study Plan
- Provide a realistic week-by-week or milestone-based study plan.

## 6. Practice Projects
- Suggest 2 to 5 practical projects relevant to the domain and level.

## 7. Recommended Tools and Resources
- Suggest tools, platforms, documentation, or learning resource types.

## 8. Final Outcome
- Describe what the learner should be able to do after completing the roadmap.

## 9. Bonus Advice
- Give concise advice to stay consistent and learn faster.

STYLE REQUIREMENTS:
- Use markdown headings and bullet points.
- Be specific, clear, and practical.
- Keep it well structured.
- Make it personalized to the user's inputs.
"""


def call_groq(prompt: str, api_key: str) -> str:
    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=0.7,
        messages=[
            {
                "role": "system",
                "content": (
                    "You create practical, realistic, and well-structured learning roadmaps. "
                    "Always produce clean markdown."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content or "No response received from the model."


def generate_download_text(ctx: dict, roadmap: str) -> str:
    header = {
        "domain": ctx["domain"],
        "level": ctx["level"],
        "duration": f'{ctx["duration_value"]} {ctx["duration_unit"]}',
        "weekly_hours": ctx["weekly_hours"],
        "goal": ctx["goal"],
        "preferences": ctx["preferences"],
    }
    return f"# Input Summary\n\n```json\n{json.dumps(header, indent=2)}\n```\n\n{roadmap}"


# -----------------------------
# Session State
# -----------------------------
if "roadmap" not in st.session_state:
    st.session_state.roadmap = ""

if "last_context" not in st.session_state:
    st.session_state.last_context = None


# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:
    st.header("About")
    st.write(
        "This app generates a personalized AI-powered learning roadmap based on your domain, skill level, and time available."
    )

    st.subheader("Examples")
    st.write("- Data Science")
    st.write("- Machine Learning")
    st.write("- Python")
    st.write("- Cybersecurity")
    st.write("- UI/UX Design")
    st.write("- Product Management")

    st.subheader("API Setup")
    st.code(
        "GROQ_API_KEY=your_key_here",
        language="bash",
    )
    st.caption("Use Streamlit secrets on deployment or an environment variable locally.")


# -----------------------------
# Main Form
# -----------------------------
with st.form("roadmap_form"):
    domain = st.text_input(
        "Domain / Field",
        placeholder="e.g. Machine Learning, Python, Data Science, UI/UX Design",
    )

    level = st.selectbox(
        "Current Skill Level",
        ["Beginner", "Intermediate", "Advanced"],
    )

    col1, col2 = st.columns(2)
    with col1:
        duration_value = st.number_input(
            "Duration Value",
            min_value=1,
            max_value=365,
            value=3,
            step=1,
        )
    with col2:
        duration_unit = st.selectbox(
            "Duration Unit",
            ["Weeks", "Months", "Days"],
        )

    weekly_hours = st.slider(
        "Study Hours Per Week",
        min_value=1,
        max_value=40,
        value=6,
    )

    goal = st.text_area(
        "Learning Goal (Optional)",
        placeholder="e.g. I want to get job-ready, build projects, prepare for interviews, or freelance.",
        height=100,
    )

    preferences = st.text_area(
        "Preferences (Optional)",
        placeholder="e.g. more project-based, focus on theory, beginner-friendly, include free resources.",
        height=100,
    )

    submitted = st.form_submit_button("Generate Roadmap")


# -----------------------------
# Generate
# -----------------------------
if submitted:
    errors = validate_inputs(domain, level, duration_value, duration_unit, weekly_hours)

    if not api_key:
        errors.append(
            "Groq API key not found. Add GROQ_API_KEY in Streamlit secrets or as an environment variable."
        )

    if errors:
        for err in errors:
            st.error(err)
    else:
        ctx = build_user_context(
            domain=domain,
            level=level,
            duration_value=duration_value,
            duration_unit=duration_unit,
            weekly_hours=weekly_hours,
            goal=goal,
            preferences=preferences,
        )

        prompt = build_prompt(ctx)

        with st.spinner("Generating your roadmap..."):
            try:
                roadmap = call_groq(prompt, api_key)
                st.session_state.roadmap = roadmap
                st.session_state.last_context = ctx
                st.success("Roadmap generated successfully.")
            except Exception as e:
                st.session_state.roadmap = ""
                st.session_state.last_context = None
                st.error(f"Error generating roadmap: {e}")


# -----------------------------
# Output
# -----------------------------
if st.session_state.roadmap:
    st.markdown("---")
    st.subheader("Your Roadmap")
    st.markdown(st.session_state.roadmap)

    download_content = generate_download_text(
        st.session_state.last_context,
        st.session_state.roadmap,
    )

    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            label="Download as Markdown",
            data=download_content,
            file_name="learning_roadmap.md",
            mime="text/markdown",
        )

    with col2:
        if st.button("Regenerate"):
            if st.session_state.last_context and api_key:
                with st.spinner("Regenerating roadmap..."):
                    try:
                        prompt = build_prompt(st.session_state.last_context)
                        st.session_state.roadmap = call_groq(prompt, api_key)
                        st.success("Roadmap regenerated.")
                    except Exception as e:
                        st.error(f"Error regenerating roadmap: {e}")

else:
    st.info("Fill in the form and click **Generate Roadmap**.")
