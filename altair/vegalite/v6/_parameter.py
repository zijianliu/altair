from __future__ import annotations

import hashlib
import json
import typing as t
from typing import TYPE_CHECKING, Any, Literal, Optional

from altair import utils
from altair.expr import core as _expr_core
from altair.utils import Undefined

from .schema import core
from .schema._typing import SelectionType_T

if TYPE_CHECKING:
    from altair.utils.schemapi import _TypeMap

    from .schema.core import (
        Binding,
        SelectionParameter,
        TopLevelSelectionParameter,
        VariableParameter,
    )


class Parameter(_expr_core.OperatorMixin):
    _schema: t.ClassVar[_TypeMap[Literal["object"]]] = {"type": "object"}

    def _compute_hash(self) -> str:
        param_type = getattr(self, "param_type", None)
        empty = getattr(self, "empty", None)
        param = getattr(self, "param", None)

        hash_data = {
            "param_type": param_type,
            "empty": empty,
        }

        if param is not None and hasattr(param, "to_dict"):
            param_dict = param.to_dict()
            param_dict_for_hash = param_dict.copy()
            if isinstance(param_dict_for_hash, dict):
                param_dict_for_hash.pop("name", None)
            hash_data["param"] = param_dict_for_hash
        else:
            hash_data["param"] = param

        hash_json = json.dumps(hash_data, sort_keys=True, default=str)
        hsh = hashlib.sha256(hash_json.encode()).hexdigest()[:16]
        return f"param_{hsh}"

    def _get_param_hash_name(self) -> str:
        return self._compute_hash()

    def __init__(
        self,
        name: str | None = None,
        empty: Optional[bool] = Undefined,
        param: Optional[
            VariableParameter | TopLevelSelectionParameter | SelectionParameter
        ] = Undefined,
        param_type: Optional[Literal["variable", "selection"]] = Undefined,
    ) -> None:
        self.empty = empty
        self.param = param
        self.param_type = param_type

        if name is None:
            name = self._get_param_hash_name()
            self._name_is_hashed = True
        else:
            self._name_is_hashed = False
        self.name = name

        if self.param is not None and not utils.is_undefined(self.param):
            self.param.name = self.name

    @utils.deprecated(
        version="5.0.0",
        alternative="to_dict",
        message="No need to call '.ref()' anymore.",
    )
    def ref(self) -> dict[str, Any]:
        return self.to_dict()

    def to_dict(self) -> dict[str, str | dict[str, Any]]:
        if self.param_type == "variable":
            return {"expr": self.name}
        elif self.param_type == "selection":
            nm: Any = self.name
            return {"param": nm.to_dict() if hasattr(nm, "to_dict") else nm}
        else:
            msg = f"Unrecognized parameter type: {self.param_type}"
            raise ValueError(msg)

    def __invert__(self) -> core.PredicateComposition | Any:
        if self.param_type == "selection":
            param_dict: dict[str, str | bool] = {"param": self.name}
            if isinstance(self.empty, bool):
                param_dict["empty"] = self.empty
            return core.PredicateComposition({"not": param_dict})
        else:
            return _expr_core.OperatorMixin.__invert__(self)

    def __and__(self, other: Any) -> core.PredicateComposition | Any:
        if self.param_type == "selection":
            self_dict: dict[str, str | bool] = {"param": self.name}
            if isinstance(self.empty, bool):
                self_dict["empty"] = self.empty
            if isinstance(other, Parameter):
                other_dict: dict[str, str | bool] = {"param": other.name}
                if isinstance(other.empty, bool):
                    other_dict["empty"] = other.empty
                other = other_dict
            return core.PredicateComposition({"and": [self_dict, other]})
        else:
            return _expr_core.OperatorMixin.__and__(self, other)

    def __or__(self, other: Any) -> core.PredicateComposition | Any:
        if self.param_type == "selection":
            self_dict: dict[str, str | bool] = {"param": self.name}
            if isinstance(self.empty, bool):
                self_dict["empty"] = self.empty
            if isinstance(other, Parameter):
                other_dict: dict[str, str | bool] = {"param": other.name}
                if isinstance(other.empty, bool):
                    other_dict["empty"] = other.empty
                other = other_dict
            return core.PredicateComposition({"or": [self_dict, other]})
        else:
            return _expr_core.OperatorMixin.__or__(self, other)

    def __repr__(self) -> str:
        return f"Parameter({self.name!r}, {self.param})"

    def _to_expr(self) -> str:
        return self.name

    def _from_expr(self, expr: "IntoExpression") -> "ParameterExpression":
        return ParameterExpression(expr=expr)

    def __getattr__(self, field_name: str) -> "_expr_core.GetAttrExpression | SelectionExpression":
        if field_name.startswith("__") and field_name.endswith("__"):
            raise AttributeError(field_name)
        _attrexpr = _expr_core.GetAttrExpression(self.name, field_name)
        if check_fields_and_encodings(self, field_name):
            return SelectionExpression(_attrexpr)
        return _expr_core.GetAttrExpression(self.name, field_name)

    def __getitem__(self, field_name: str) -> "_expr_core.GetItemExpression":
        return _expr_core.GetItemExpression(self.name, field_name)


class ParameterExpression(_expr_core.OperatorMixin):
    _schema: t.ClassVar[_TypeMap[Literal["object"]]] = {"type": "object"}

    def __init__(self, expr: "IntoExpression") -> None:
        self.expr = expr

    def to_dict(self) -> dict[str, str]:
        return {"expr": repr(self.expr)}

    def _to_expr(self) -> str:
        return repr(self.expr)

    def _from_expr(self, expr: "IntoExpression") -> "ParameterExpression":
        return ParameterExpression(expr=expr)


class SelectionExpression(_expr_core.OperatorMixin):
    _schema: t.ClassVar[_TypeMap[Literal["object"]]] = {"type": "object"}

    def __init__(self, expr: "IntoExpression") -> None:
        self.expr = expr

    def to_dict(self) -> dict[str, str]:
        return {"expr": repr(self.expr)}

    def _to_expr(self) -> str:
        return repr(self.expr)

    def _from_expr(self, expr: "IntoExpression") -> "SelectionExpression":
        return SelectionExpression(expr=expr)


def check_fields_and_encodings(parameter: Parameter, field_name: str) -> bool:
    param = parameter.param
    if utils.is_undefined(param) or isinstance(param, core.VariableParameter):
        return False
    for prop in ["fields", "encodings"]:
        try:
            if field_name in getattr(param.select, prop):
                return True
        except (AttributeError, TypeError):
            pass
    return False


def _make_param_obj(
    temp_name: str,
    value: Optional[Any],
    bind: Optional["Binding"],
    expr: Optional[str | core.Expr | _expr_core.Expression],
    kwds: dict[str, Any],
) -> tuple[
    VariableParameter | TopLevelSelectionParameter | SelectionParameter,
    Literal["variable", "selection"],
]:
    if "select" in kwds:
        select = kwds.pop("select")
        param_obj: (
            VariableParameter | TopLevelSelectionParameter | SelectionParameter
        ) = core.SelectionParameter(
            name=temp_name, select=select, value=value, bind=bind, **kwds
        )
        param_type: Literal["variable", "selection"] = "selection"
    elif "views" in kwds:
        param_obj = core.TopLevelSelectionParameter(name=temp_name, value=value, **kwds)
        param_type = "selection"
    else:
        param_obj = core.VariableParameter(
            name=temp_name, value=value, bind=bind, expr=expr, **kwds
        )
        param_type = "variable"

    return param_obj, param_type


def param(
    name: str | None = None,
    value: Optional[Any] = Undefined,
    bind: Optional["Binding"] = Undefined,
    empty: Optional[bool] = Undefined,
    expr: Optional[str | core.Expr | _expr_core.Expression] = Undefined,
    **kwds: Any,
) -> Parameter:
    temp_name = "__TEMP__"

    if _init := kwds.pop("init", None):
        utils.deprecated_warn(
            "The 'init' argument is deprecated. Use 'value' instead.",
            version="5.0.0",
        )
        if utils.is_undefined(value):
            value = _init

    param_obj, param_type = _make_param_obj(temp_name, value, bind, expr, kwds)

    parameter = Parameter(
        name=temp_name, empty=empty, param=param_obj, param_type=param_type
    )

    if name is not None:
        parameter.name = str(name)
        if parameter.param is not Undefined:
            param_obj = t.cast(
                "VariableParameter | TopLevelSelectionParameter | SelectionParameter",
                parameter.param,
            )
            param_obj.name = str(name)
    else:
        hash_name = parameter._get_param_hash_name()
        parameter.name = hash_name
        parameter._name_is_hashed = True
        if parameter.param is not Undefined:
            param_obj = t.cast(
                "VariableParameter | TopLevelSelectionParameter | SelectionParameter",
                parameter.param,
            )
            param_obj.name = hash_name

    return parameter


def _selection(type: Optional[SelectionType_T] = Undefined, **kwds: Any) -> Parameter:
    param_kwds_names = {"name", "bind", "value", "empty", "init", "views"}
    param_kwds = {key: kwds.pop(key) for key in param_kwds_names & kwds.keys()}

    select: core.IntervalSelectionConfig | core.PointSelectionConfig
    if type == "interval":
        select = core.IntervalSelectionConfig(type=type, **kwds)
    elif type == "point":
        select = core.PointSelectionConfig(type=type, **kwds)
    elif type in {"single", "multi"}:
        select = core.PointSelectionConfig(type="point", **kwds)
        utils.deprecated_warn(
            "The types `single` and `multi` are now combined.",
            version="5.0.0",
            alternative="selection_point()",
        )
    else:
        msg = """'type' must be 'point' or 'interval'"""
        raise ValueError(msg)

    name = param_kwds.pop("name", None)
    value = param_kwds.pop("value", Undefined)
    bind = param_kwds.pop("bind", Undefined)
    empty = param_kwds.pop("empty", Undefined)
    expr = param_kwds.pop("expr", Undefined)
    return param(
        select=select,
        name=name,
        value=value,
        bind=bind,
        empty=empty,
        expr=expr,
        **param_kwds,
    )


@utils.deprecated(
    version="5.0.0",
    alternative="'selection_point()' or 'selection_interval()'",
    message="These functions also include more helpful docstrings.",
)
def selection(type: Optional[SelectionType_T] = Undefined, **kwds: Any) -> Parameter:
    return _selection(type=type, **kwds)


def selection_interval(
    name: str | None = None,
    value: Optional[Any] = Undefined,
    bind: Optional["Binding"] = Undefined,
    empty: Optional[bool] = Undefined,
    **kwds: Any,
) -> Parameter:
    return _selection(
        type="interval",
        name=name,
        value=value,
        bind=bind,
        empty=empty,
        **kwds,
    )


def selection_point(
    name: str | None = None,
    value: Optional[Any] = Undefined,
    bind: Optional["Binding"] = Undefined,
    empty: Optional[bool] = Undefined,
    **kwds: Any,
) -> Parameter:
    return _selection(
        type="point",
        name=name,
        value=value,
        bind=bind,
        empty=empty,
        **kwds,
    )


@utils.deprecated(
    version="5.0.0",
    alternative="selection_point()",
    message="The function `selection_single` is now `selection_point`.",
)
def selection_single(
    name: str | None = None,
    value: Optional[Any] = Undefined,
    bind: Optional["Binding"] = Undefined,
    empty: Optional[bool] = Undefined,
    **kwds: Any,
) -> Parameter:
    return _selection(
        type="single",
        name=name,
        value=value,
        bind=bind,
        empty=empty,
        **kwds,
    )


@utils.deprecated(
    version="5.0.0",
    alternative="selection_point()",
    message="The function `selection_multi` is now `selection_point`.",
)
def selection_multi(
    name: str | None = None,
    value: Optional[Any] = Undefined,
    bind: Optional["Binding"] = Undefined,
    empty: Optional[bool] = Undefined,
    **kwds: Any,
) -> Parameter:
    return _selection(
        type="multi",
        name=name,
        value=value,
        bind=bind,
        empty=empty,
        **kwds,
    )
