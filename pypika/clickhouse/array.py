from __future__ import annotations

import abc

from pypika.terms import (
    Field,
    Function,
    Term,
)
from pypika.utils import format_alias_sql


class Array(Term):
    def __init__(
        self, values: list, converter_cls=None, converter_options: dict | None = None, alias: str | None = None
    ):
        super().__init__(alias)
        self._values = values
        self._converter_cls = converter_cls
        self._converter_options = converter_options or dict()

    def get_sql(self):
        pass


class HasAny(Function):
    def __init__(
        self,
        left_array: Array or Field,
        right_array: Array or Field,
        alias: str | None = None,
        schema: str | None = None,
    ):
        self._left_array = left_array
        self._right_array = right_array
        self.alias = alias
        self.schema = schema
        self.args = ()
        self.name = "hasAny"

    def get_sql(self, with_alias=False, with_namespace=False, quote_char=None, dialect=None, **kwargs):
        pass


class _AbstractArrayFunction(Function, metaclass=abc.ABCMeta):
    def __init__(self, array: Array or Field, alias: str | None = None, schema: str | None = None):
        self.schema = schema
        self.alias = alias
        self.name = self.clickhouse_function()
        self._array = array

    def get_sql(self, with_namespace=False, quote_char=None, dialect=None, **kwargs):
        pass

    @classmethod
    @abc.abstractmethod
    def clickhouse_function(cls) -> str:
        pass


class NotEmpty(_AbstractArrayFunction):
    @classmethod
    def clickhouse_function(cls) -> str:
        pass


class Empty(_AbstractArrayFunction):
    @classmethod
    def clickhouse_function(cls) -> str:
        pass


class Length(_AbstractArrayFunction):
    @classmethod
    def clickhouse_function(cls) -> str:
        pass
