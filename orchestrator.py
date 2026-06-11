"""Agentic orchestration: research -> write -> (review <-> revise) loop.

This is what sets the project apart from a single LLM call: the Editor scores
each draft against a rubric and, when it falls short of the quality bar, sends
targeted feedback back to the Writer, who revises. The loop repeats until the
work passes or a revision cap is hit. Every meaningful step is emitted as an
event so the UI can render the collaboration live.
"""

import json
from typing import Callable

from crewai import Crew, Process, Task

from agents import editor_agent, make_llm, researcher_agent, writer_agent
from metrics import text_metrics
from models import EditorReview

Emit = Callable[[dict], None]


def _step_callback(emit: Emit, agent_key: str):
    """Forward CrewAI intermediate steps (tool calls, thoughts) to the UI."""

    def cb(step):
        try:
            tool = getattr(step, "tool", None)
            if tool:
                tool_input = getattr(step, "tool_input", "") or ""
                emit(
                    {
                        "type": "activity",
                        "agent": agent_key,
                        "kind": "tool",
                        "text": f"{tool} → {str(tool_input)[:140]}",
                    }
                )
                return
            thought = getattr(step, "text", None) or getattr(step, "thought", None)
            if thought:
                snippet = " ".join(str(thought).split())[:160]
                if snippet:
                    emit(
                        {
                            "type": "activity",
                            "agent": agent_key,
                            "kind": "thought",
                            "text": snippet,
                        }
                    )
        except Exception:
            pass  # observability must never break the run

    return cb


def _run_task(agent, agent_key, description, expected, emit, output_json=None):
    """Run a single agent/task as a one-task crew and return its TaskOutput."""
    task = Task(
        description=description,
        expected_output=expected,
        agent=agent,
        output_json=output_json,
    )
    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        step_callback=_step_callback(emit, agent_key),
        verbose=False,
    )
    crew.kickoff()
    return task.output


def _parse_review(task_output) -> EditorReview:
    """Robustly coerce the Editor's output into an EditorReview."""
    data = None
    if getattr(task_output, "json_dict", None):
        data = task_output.json_dict
    elif getattr(task_output, "pydantic", None):
        return task_output.pydantic
    else:
        raw = task_output.raw or ""
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end != -1:
            data = json.loads(raw[start : end + 1])
    if data is None:
        raise ValueError("Editor did not return parseable JSON.")
    return EditorReview(**data)


def run_studio(
    topic: str,
    tone: str,
    emit: Emit,
    quality_bar: int = 85,
    max_revisions: int = 2,
) -> None:
    """Drive the full agentic pipeline, emitting events as it goes."""
    llm = make_llm()
    researcher = researcher_agent(llm)
    writer = writer_agent(llm)
    editor = editor_agent(llm)

    # ---- 1. Research -------------------------------------------------------
    emit({"type": "phase", "phase": "research", "label": "Researching"})
    emit({"type": "agent", "agent": "researcher", "status": "start"})
    research = _run_task(
        researcher,
        "researcher",
        (
            f"Research the topic: '{topic}'. Use the Web Search tool to find "
            "current, concrete information. Produce 8-12 key points covering "
            "facts, statistics, recent developments, and at least one "
            "non-obvious angle. Note sources where you have them."
        ),
        "A bulleted list of 8-12 sharp key points, with sources where available.",
        emit,
    )
    research_text = research.raw
    emit({"type": "output", "agent": "researcher", "content": research_text})
    emit({"type": "agent", "agent": "researcher", "status": "done"})

    # ---- 2. First draft ----------------------------------------------------
    emit({"type": "phase", "phase": "write", "label": "Drafting"})
    emit({"type": "agent", "agent": "writer", "status": "start"})
    draft_out = _run_task(
        writer,
        "writer",
        (
            f"Using ONLY the research below, write an article of roughly 600 "
            f"words about '{topic}' in a {tone} tone. Open with a strong hook, "
            "use 2-4 subheaded body sections, and close with a memorable "
            "conclusion. Use markdown. Do not invent facts.\n\n"
            f"RESEARCH:\n{research_text}"
        ),
        "A ~600-word markdown article: hook, subheaded sections, conclusion.",
        emit,
    )
    draft = draft_out.raw
    emit({"type": "output", "agent": "writer", "content": draft})
    emit({"type": "agent", "agent": "writer", "status": "done"})

    # ---- 3. Review <-> revise loop (the agentic core) ----------------------
    best_review = None
    rounds_run = 0
    total_rounds = max_revisions + 1

    for round_no in range(1, total_rounds + 1):
        rounds_run = round_no
        emit(
            {
                "type": "phase",
                "phase": "review",
                "label": f"Reviewing (round {round_no})",
                "round": round_no,
            }
        )
        emit({"type": "agent", "agent": "editor", "status": "start"})

        review_out = _run_task(
            editor,
            "editor",
            (
                f"You are reviewing a draft article about '{topic}' that must "
                f"read in a {tone} tone and land near 600 words.\n\n"
                "Score it honestly (0-100) on each rubric dimension: clarity, "
                "engagement, structure, tone_match, accuracy, and give an "
                "overall_score. Be a tough grader. Then write specific, "
                "actionable feedback the writer can act on. Also produce your "
                "best polished version now: a strong title, an SEO "
                "meta_description (<=160 chars), and the polished article BODY "
                "in markdown (no title line, no meta line in the body). "
                "Set needs_revision to true if overall_score is below "
                f"{quality_bar}.\n\nDRAFT:\n{draft}"
            ),
            "A JSON object matching the EditorReview schema.",
            emit,
            output_json=EditorReview,
        )

        try:
            review = _parse_review(review_out)
        except Exception as exc:
            emit({"type": "error", "message": f"Could not parse review: {exc}"})
            return

        emit(
            {
                "type": "review",
                "round": round_no,
                "overall": review.overall_score,
                "dimensions": {
                    "clarity": review.clarity,
                    "engagement": review.engagement,
                    "structure": review.structure,
                    "tone_match": review.tone_match,
                    "accuracy": review.accuracy,
                },
                "feedback": review.feedback,
            }
        )
        emit({"type": "agent", "agent": "editor", "status": "done"})

        if best_review is None or review.overall_score > best_review.overall_score:
            best_review = review

        # Quality gate: ship it if it clears the bar or we've hit the cap.
        if review.overall_score >= quality_bar or round_no == total_rounds:
            break

        # Otherwise: send feedback back to the Writer and revise.
        emit(
            {
                "type": "phase",
                "phase": "revise",
                "label": f"Revising (round {round_no})",
                "round": round_no,
            }
        )
        emit({"type": "agent", "agent": "writer", "status": "start"})
        revised_out = _run_task(
            writer,
            "writer",
            (
                f"Revise your ~600-word {tone} article about '{topic}'. The "
                "editor scored it below the quality bar. Address every point of "
                "the feedback precisely; keep what already works. Return the "
                "full revised article in markdown.\n\n"
                f"EDITOR FEEDBACK:\n{review.feedback}\n\n"
                f"CURRENT DRAFT:\n{draft}"
            ),
            "The full revised ~600-word markdown article.",
            emit,
        )
        draft = revised_out.raw
        emit({"type": "output", "agent": "writer", "content": draft})
        emit({"type": "agent", "agent": "writer", "status": "done"})

    # ---- 4. Publish --------------------------------------------------------
    metrics = text_metrics(best_review.final_article)
    emit(
        {
            "type": "complete",
            "title": best_review.title,
            "meta": best_review.meta_description,
            "article": best_review.final_article,
            "score": best_review.overall_score,
            "dimensions": {
                "clarity": best_review.clarity,
                "engagement": best_review.engagement,
                "structure": best_review.structure,
                "tone_match": best_review.tone_match,
                "accuracy": best_review.accuracy,
            },
            "rounds": rounds_run,
            "passed": best_review.overall_score >= quality_bar,
            "quality_bar": quality_bar,
            "metrics": metrics,
        }
    )
