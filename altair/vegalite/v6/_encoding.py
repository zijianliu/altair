from __future__ import annotations

import typing as t
from typing import TYPE_CHECKING, Any, Optional

import narwhals.stable.v1 as nw

from altair import utils
from altair.utils import infer_encoding_types as _infer_encoding_types
from altair.utils.schemapi import Undefined

from .schema import core

if TYPE_CHECKING:
    from altair.typing import Optional as Opt

    from .schema._typing import Map
    from .schema.channels import Column, Facet, Row


def _prepare_encoding_kwargs(
    kwargs: dict[str, Any], args: tuple[Any, ...]
) -> dict[str, Any]:
    if args:
        kwargs = {k: v for k, v in kwargs.items() if v is not Undefined}
    kwargs = _infer_encoding_types(args, kwargs)
    return kwargs


def _merge_encoding(
    existing_encoding: core.FacetedEncoding | dict[str, Any] | None,
    new_kwargs: dict[str, Any],
) -> core.FacetedEncoding:
    if existing_encoding is None:
        encoding = {}
    elif isinstance(existing_encoding, core.VegaLiteSchema):
        encoding = {
            k: v for k, v in existing_encoding._kwds.items() if v is not Undefined
        }
    else:
        encoding = dict(existing_encoding)

    encoding.update(new_kwargs)
    return core.FacetedEncoding(**encoding)


def _parse_facet_field(
    field: str | Any, data: nw.DataFrame | Any | None
) -> core.FacetFieldDef:
    if isinstance(field, str):
        return core.FacetFieldDef(**utils.parse_shorthand(field, data))
    else:
        return field


def _resolve_facet_mapping(
    facet_mapping: "FacetMapping",
    context: dict[str, Any],
) -> dict[str, Any]:
    result = {}
    if hasattr(facet_mapping, "row") and facet_mapping.row is not Undefined:
        if isinstance(facet_mapping.row, str):
            data = context.get("data", None)
            result["row"] = _parse_facet_field(facet_mapping.row, data)
        else:
            result["row"] = facet_mapping.row

    if hasattr(facet_mapping, "column") and facet_mapping.column is not Undefined:
        if isinstance(facet_mapping.column, str):
            data = context.get("data", None)
            result["column"] = _parse_facet_field(facet_mapping.column, data)
        else:
            result["column"] = facet_mapping.column

    return result


class EncodingBuilder:
    def __init__(self, encoding: Optional[core.FacetedEncoding] = None):
        self._encoding = encoding

    def update(
        self,
        *args: Any,
        angle: Optional[Any] = Undefined,
        color: Optional[Any] = Undefined,
        column: Optional[Any] = Undefined,
        description: Optional[Any] = Undefined,
        detail: Optional[Any] = Undefined,
        facet: Optional[Any] = Undefined,
        fill: Optional[Any] = Undefined,
        fillOpacity: Optional[Any] = Undefined,
        href: Optional[Any] = Undefined,
        key: Optional[Any] = Undefined,
        latitude: Optional[Any] = Undefined,
        latitude2: Optional[Any] = Undefined,
        longitude: Optional[Any] = Undefined,
        longitude2: Optional[Any] = Undefined,
        opacity: Optional[Any] = Undefined,
        order: Optional[Any] = Undefined,
        radius: Optional[Any] = Undefined,
        radius2: Optional[Any] = Undefined,
        row: Optional[Any] = Undefined,
        shape: Optional[Any] = Undefined,
        size: Optional[Any] = Undefined,
        stroke: Optional[Any] = Undefined,
        strokeDash: Optional[Any] = Undefined,
        strokeOpacity: Optional[Any] = Undefined,
        strokeWidth: Optional[Any] = Undefined,
        text: Optional[Any] = Undefined,
        theta: Optional[Any] = Undefined,
        theta2: Optional[Any] = Undefined,
        time: Optional[Any] = Undefined,
        tooltip: Optional[Any] = Undefined,
        url: Optional[Any] = Undefined,
        x: Optional[Any] = Undefined,
        x2: Optional[Any] = Undefined,
        xError: Optional[Any] = Undefined,
        xError2: Optional[Any] = Undefined,
        xOffset: Optional[Any] = Undefined,
        y: Optional[Any] = Undefined,
        y2: Optional[Any] = Undefined,
        yError: Optional[Any] = Undefined,
        yError2: Optional[Any] = Undefined,
        yOffset: Optional[Any] = Undefined,
        **kwargs: Any,
    ) -> core.FacetedEncoding:
        encoding_kwargs = {
            "angle": angle,
            "color": color,
            "column": column,
            "description": description,
            "detail": detail,
            "facet": facet,
            "fill": fill,
            "fillOpacity": fillOpacity,
            "href": href,
            "key": key,
            "latitude": latitude,
            "latitude2": latitude2,
            "longitude": longitude,
            "longitude2": longitude2,
            "opacity": opacity,
            "order": order,
            "radius": radius,
            "radius2": radius2,
            "row": row,
            "shape": shape,
            "size": size,
            "stroke": stroke,
            "strokeDash": strokeDash,
            "strokeOpacity": strokeOpacity,
            "strokeWidth": strokeWidth,
            "text": text,
            "theta": theta,
            "theta2": theta2,
            "time": time,
            "tooltip": tooltip,
            "url": url,
            "x": x,
            "x2": x2,
            "xError": xError,
            "xError2": xError2,
            "xOffset": xOffset,
            "y": y,
            "y2": y2,
            "yError": yError,
            "yError2": yError2,
            "yOffset": yOffset,
        }

        encoding_kwargs.update(kwargs)
        prepared_kwargs = _prepare_encoding_kwargs(encoding_kwargs, args)

        return _merge_encoding(self._encoding, prepared_kwargs)


class FacetMapping(core.FacetMapping):
    _class_is_valid_at_instantiation = False

    def __init__(
        self,
        column: Opt[str | core.FacetFieldDef | Column] = Undefined,
        row: Opt[str | core.FacetFieldDef | Row] = Undefined,
        **kwargs: Any,
    ) -> None:
        super().__init__(column=column, row=row, **kwargs)

    def to_dict(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        copy = self.copy(deep=False)
        context = kwargs.get("context", {})
        data = context.get("data", None)

        if isinstance(self.row, str):
            copy.row = core.FacetFieldDef(**utils.parse_shorthand(self.row, data))
        if isinstance(self.column, str):
            copy.column = core.FacetFieldDef(**utils.parse_shorthand(self.column, data))

        return super(FacetMapping, copy).to_dict(*args, **kwargs)
