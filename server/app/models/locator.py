from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class ArtifactLocator(BaseModel):
    """The whole artifact refers to the entity (no spatial/temporal crop yet)."""

    kind: Literal["artifact"] = "artifact"


class BBoxLocator(BaseModel):
    """Axis-aligned box in normalized artifact coordinates, origin top-left."""

    kind: Literal["bbox"] = "bbox"
    x: float
    y: float
    width: float
    height: float


class PolygonLocator(BaseModel):
    kind: Literal["polygon"] = "polygon"
    points: list[tuple[float, float]]


class MaskLocator(BaseModel):
    """Segmentation mask stored by uri or as another artifact, never inlined pixels."""

    kind: Literal["mask"] = "mask"
    uri: str | None = None
    artifact_id: str | None = None
    format: str = "png"


class TextSpanLocator(BaseModel):
    kind: Literal["text_span"] = "text_span"
    start: int
    end: int
    page: int | None = None


class TimeRangeLocator(BaseModel):
    kind: Literal["time_range"] = "time_range"
    start_seconds: float
    end_seconds: float | None = None


class SpatioTemporalLocator(BaseModel):
    kind: Literal["spatiotemporal"] = "spatiotemporal"
    start_seconds: float
    end_seconds: float | None = None
    spatial: Annotated[
        BBoxLocator | PolygonLocator | MaskLocator,
        Field(discriminator="kind"),
    ]


Locator = Annotated[
    Union[
        ArtifactLocator,
        BBoxLocator,
        PolygonLocator,
        MaskLocator,
        TextSpanLocator,
        TimeRangeLocator,
        SpatioTemporalLocator,
    ],
    Field(discriminator="kind"),
]
