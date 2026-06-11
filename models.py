"""Structured schema the Editor agent returns each review round."""

from pydantic import BaseModel, Field


class EditorReview(BaseModel):
    """The Editor's rubric evaluation plus its polished version of the draft."""

    overall_score: int = Field(..., ge=0, le=100, description="0-100 overall quality")
    clarity: int = Field(..., ge=0, le=100)
    engagement: int = Field(..., ge=0, le=100)
    structure: int = Field(..., ge=0, le=100)
    tone_match: int = Field(..., ge=0, le=100)
    accuracy: int = Field(..., ge=0, le=100)
    needs_revision: bool = Field(
        ..., description="True if the Writer should revise before publishing"
    )
    feedback: str = Field(
        ..., description="Specific, actionable notes for the Writer to act on"
    )
    title: str = Field(..., description="Compelling article title (no markdown)")
    meta_description: str = Field(
        ..., description="SEO meta description, max 160 characters"
    )
    final_article: str = Field(
        ...,
        description="The polished article BODY in markdown, with no title line "
        "and no meta description line — body only.",
    )
