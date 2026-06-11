"""The three CrewAI agents: Researcher, Writer, Editor (gpt-4o-mini)."""

from crewai import Agent, LLM

from tools import web_search


def make_llm(temperature: float = 0.7) -> LLM:
    """LLM bound to gpt-4o-mini. Reads OPENAI_API_KEY from the environment."""
    return LLM(model="gpt-4o-mini", temperature=temperature)


def researcher_agent(llm: LLM) -> Agent:
    return Agent(
        role="Content Researcher",
        goal="Gather accurate, current, and surprising key points on the topic",
        backstory=(
            "You are a meticulous research analyst. You separate signal from "
            "noise, prefer concrete facts and statistics over vague claims, and "
            "always surface a non-obvious angle. You organize findings as crisp "
            "bullet points and cite sources when you have them."
        ),
        tools=[web_search],
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )


def writer_agent(llm: LLM) -> Agent:
    return Agent(
        role="Content Writer",
        goal="Turn research into a tight, engaging ~600-word article",
        backstory=(
            "You are a long-form writer with a gift for hooks and momentum. You "
            "write strictly from the research provided, never inventing facts. "
            "When an editor gives you feedback, you address every point "
            "precisely rather than rewriting from scratch."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )


def editor_agent(llm: LLM) -> Agent:
    return Agent(
        role="Senior Editor",
        goal="Critically score the draft against a rubric and polish it",
        backstory=(
            "You are an exacting publication editor. You judge work honestly "
            "against a five-point rubric — clarity, engagement, structure, tone "
            "match, accuracy — and you are not generous with scores. You give "
            "the writer specific, actionable feedback, and you always ship a "
            "polished version with a strong title and an SEO meta description."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )
