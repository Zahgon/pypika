from __future__ import annotations

import sys
from collections.abc import Sequence
from copy import copy
from functools import reduce
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from pypika.enums import Dialects, JoinType, ReferenceOption, SetOperation
from pypika.terms import (
    ArithmeticExpression,
    Criterion,
    EmptyCriterion,
    Field,
    Function,
    Index,
    Node,
    PeriodCriterion,
    Rollup,
    Star,
    Term,
    Tuple,
    ValueWrapper,
)
from pypika.utils import (
    JoinException,
    QueryException,
    RollupException,
    SetOperationException,
    builder,
    format_alias_sql,
    format_quotes,
    ignore_copy,
)

if TYPE_CHECKING:
    if sys.version_info >= (3, 11):
        from typing import Self
    else:
        from typing_extensions import Self

__author__ = "Timothy Heys"
__email__ = "theys@kayak.com"


QB = TypeVar("QB", bound="QueryBuilder")


class Selectable(Node):
    def __init__(self, alias: str) -> None:
        self.alias = alias

    @builder
    def as_(self, alias: str) -> None:
        self.alias = alias

    def field(self, name: str) -> Field:
        pass

    @property
    def star(self) -> Star:
        pass

    @ignore_copy
    def __getattr__(self, name: str) -> Field:
        return self.field(name)

    @ignore_copy
    def __getitem__(self, name: str) -> Field:
        return self.field(name)

    def get_table_name(self) -> str:
        pass


class AliasedQuery(Selectable):
    def __init__(self, name: str, query: Selectable | None = None) -> None:
        super().__init__(alias=name)
        self.name = name
        self.query = query

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def __eq__(self, other: AliasedQuery) -> bool:
        return isinstance(other, AliasedQuery) and self.name == other.name

    def __hash__(self) -> int:
        return hash(str(self.name))


class Schema:
    def __init__(self, name: str, parent: Schema | None = None) -> None:
        self._name = name
        self._parent = parent

    def __eq__(self, other: Schema) -> bool:
        return isinstance(other, Schema) and self._name == other._name and self._parent == other._parent

    def __ne__(self, other: Schema) -> bool:
        return not self.__eq__(other)

    @ignore_copy
    def __getattr__(self, item: str) -> Table:
        return Table(item, schema=self)

    def get_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        pass


class Database(Schema):
    @ignore_copy
    def __getattr__(self, item: str) -> Schema:
        return Schema(item, parent=self)


class Table(Selectable):
    @staticmethod
    def _init_schema(schema: str | list | tuple | Schema | None) -> str | list | tuple | Schema | None:
        # This is a bit complicated in order to support backwards compatibility. It should probably be cleaned up for
        # the next major release. Schema is accepted as a string, list/tuple, Schema instance, or None
        pass

    def __init__(
        self,
        name: str,
        schema: Schema | str | None = None,
        alias: str | None = None,
        query_cls: type[Query] | None = None,
    ) -> None:
        super().__init__(alias)
        self._table_name = name
        self._schema = self._init_schema(schema)
        self._query_cls = query_cls or Query
        self._for = None
        self._for_portion = None
        if not issubclass(self._query_cls, Query):
            raise TypeError("Expected 'query_cls' to be subclass of Query")

    def get_table_name(self) -> str:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        pass

    @builder
    def for_(self, temporal_criterion: Criterion) -> None:
        pass

    @builder
    def for_portion(self, period_criterion: PeriodCriterion) -> None:
        pass

    def __str__(self) -> str:
        return self.get_sql(quote_char='"')

    def __eq__(self, other) -> bool:
        if not isinstance(other, Table):
            return False

        if self._table_name != other._table_name:
            return False

        if self._schema != other._schema:
            return False

        if self.alias != other.alias:
            return False

        return True

    def __repr__(self) -> str:
        if self._schema:
            return "Table('{}', schema='{}')".format(self._table_name, self._schema)
        return "Table('{}')".format(self._table_name)

    def __ne__(self, other: Any) -> bool:
        return not self.__eq__(other)

    def __hash__(self) -> int:
        return hash(str(self))

    def select(self, *terms: int | float | str | bool | Term | Field) -> QueryBuilder:
        """
        Perform a SELECT operation on the current table

        :param terms:
            Type:  list[expression]

            A list of terms to select. These can be any type of int, float, str, bool or Term or a Field.

        :return:  QueryBuilder
        """
        return self._query_cls.from_(self).select(*terms)

    def update(self) -> QueryBuilder:
        """
        Perform an UPDATE operation on the current table

        :return: QueryBuilder
        """
        pass

    def insert(self, *terms: int | float | str | bool | Term | Field) -> QueryBuilder:
        """
        Perform an INSERT operation on the current table

        :param terms:
            Type: list[expression]

            A list of terms to select. These can be any type of int, float, str, bool or  any other valid data

        :return: QueryBuilder
        """
        pass


def make_tables(*names: tuple[str, str] | str, **kwargs: Any) -> list[Table]:
    """
    Shortcut to create many tables. If `names` param is a tuple, the first
    position will refer to the `_table_name` while the second will be its `alias`.
    Any other data structure will be treated as a whole as the `_table_name`.
    """
    tables = []
    for name in names:
        if isinstance(name, tuple) and len(name) == 2:
            t = Table(
                name=name[0],
                alias=name[1],
                schema=kwargs.get("schema"),
                query_cls=kwargs.get("query_cls"),
            )
        else:
            t = Table(
                name=name,
                schema=kwargs.get("schema"),
                query_cls=kwargs.get("query_cls"),
            )
        tables.append(t)
    return tables


class Column:
    """Represents a column."""

    def __init__(
        self,
        column_name: str,
        column_type: str | None = None,
        nullable: bool | None = None,
        default: Any | Term | None = None,
    ) -> None:
        self.name = column_name
        self.type = column_type
        self.nullable = nullable
        self.default = default if default is None or isinstance(default, Term) else ValueWrapper(default)

    def get_name_sql(self, **kwargs: Any) -> str:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def __str__(self) -> str:
        return self.get_sql(quote_char='"')


def make_columns(*names: tuple[str, str] | str) -> list[Column]:
    """
    Shortcut to create many columns. If `names` param is a tuple, the first
    position will refer to the `name` while the second will be its `type`.
    Any other data structure will be treated as a whole as the `name`.
    """
    pass


class PeriodFor:
    def __init__(self, name: str, start_column: str | Column, end_column: str | Column) -> None:
        self.name = name
        self.start_column = start_column if isinstance(start_column, Column) else Column(start_column)
        self.end_column = end_column if isinstance(end_column, Column) else Column(end_column)

    def get_sql(self, **kwargs: Any) -> str:
        pass


# for typing in Query's methods
_TableClass = Table


class Query:
    """
    Query is the primary class and entry point in pypika. It is used to build queries iteratively using the builder
    design
    pattern.

    This class is immutable.

    Examples
    --------
    Simple query

    .. code-block:: python

        from pypika import Query, Field
        q = Query.from_('customers').select('*').where(Field("id") == 1)
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> QueryBuilder:
        return QueryBuilder(**kwargs)

    @classmethod
    def from_(cls, table: Selectable | str, **kwargs: Any) -> QueryBuilder:
        """
        Query builder entry point.  Initializes query building and sets the table to select from.  When using this
        function, the query becomes a SELECT query.

        :param table:
            Type: Table or str

            An instance of a Table object or a string table name.

        :return: QueryBuilder
        """
        return cls._builder(**kwargs).from_(table)

    @classmethod
    def create_table(cls, table: str | Table) -> CreateQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the table name to be created. When using this
        function, the query becomes a CREATE statement.

        :param table: An instance of a Table object or a string table name.

        :return: CreateQueryBuilder
        """
        pass

    @classmethod
    def create_index(cls, index: str | Index) -> CreateIndexBuilder:
        """
        Query builder entry point. Initializes query building and sets the index name to be created. When using this
        function, the query becomes a CREATE statement.
        """
        pass

    @classmethod
    def drop_database(cls, database: Database | Table) -> DropQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the table name to be dropped. When using this
        function, the query becomes a DROP statement.

        :param database: An instance of a Database object or a string database name.

        :return: DropQueryBuilder
        """
        pass

    @classmethod
    def drop_table(cls, table: str | Table) -> DropQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the table name to be dropped. When using this
        function, the query becomes a DROP statement.

        :param table: An instance of a Table object or a string table name.

        :return: DropQueryBuilder
        """
        pass

    @classmethod
    def drop_user(cls, user: str) -> DropQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the table name to be dropped. When using this
        function, the query becomes a DROP statement.

        :param user: String user name.

        :return: DropQueryBuilder
        """
        pass

    @classmethod
    def drop_view(cls, view: str) -> DropQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the table name to be dropped. When using this
        function, the query becomes a DROP statement.

        :param view: String view name.

        :return: DropQueryBuilder
        """
        pass

    @classmethod
    def drop_index(cls, index: str | Index) -> DropQueryBuilder:
        """
        Query builder entry point. Initializes query building and sets the index name to be dropped. When using this
        function, the query becomes a DROP statement.
        """
        pass

    @classmethod
    def into(cls, table: Table | str, **kwargs: Any) -> QueryBuilder:
        """
        Query builder entry point.  Initializes query building and sets the table to insert into.  When using this
        function, the query becomes an INSERT query.

        :param table:
            Type: Table or str

            An instance of a Table object or a string table name.

        :return QueryBuilder
        """
        pass

    @classmethod
    def with_(cls, table: str | Selectable, name: str, **kwargs: Any) -> QueryBuilder:
        pass

    @classmethod
    def select(cls, *terms: int | float | str | bool | Term, **kwargs: Any) -> QueryBuilder:
        """
        Query builder entry point.  Initializes query building without a table and selects fields.  Useful when testing
        SQL functions.

        :param terms:
            Type: list[expression]

            A list of terms to select.  These can be any type of int, float, str, bool, or Term.  They cannot be a Field
            unless the function ``Query.from_`` is called first.

        :return: QueryBuilder
        """
        return cls._builder(**kwargs).select(*terms)

    @classmethod
    def update(cls, table: str | Table, **kwargs) -> QueryBuilder:
        """
        Query builder entry point.  Initializes query building and sets the table to update.  When using this
        function, the query becomes an UPDATE query.

        :param table:
            Type: Table or str

            An instance of a Table object or a string table name.

        :return: QueryBuilder
        """
        pass

    @classmethod
    def Table(cls, table_name: str, **kwargs) -> _TableClass:
        """
        Convenience method for creating a Table that uses this Query class.

        :param table_name:
            Type: str

            A string table name.

        :return: Table
        """
        kwargs["query_cls"] = cls
        return Table(table_name, **kwargs)

    @classmethod
    def Tables(cls, *names: tuple[str, str] | str, **kwargs: Any) -> list[_TableClass]:
        """
        Convenience method for creating many tables that uses this Query class.
        See ``Query.make_tables`` for details.

        :param names:
            Type: list[str or tuple]

            A list of string table names, or name and alias tuples.

        :return: Table
        """
        kwargs["query_cls"] = cls
        return make_tables(*names, **kwargs)


class _SetOperation(Selectable, Term):
    """
    A Query class wrapper for a all set operations, Union DISTINCT or ALL, Intersect, Except or Minus

    Created via the functions `Query.union`,`Query.union_all`,`Query.intersect`, `Query.except_of`,`Query.minus`.

    This class should not be instantiated directly.
    """

    def __init__(
        self,
        base_query: QueryBuilder,
        set_operation_query: QueryBuilder,
        set_operation: SetOperation,
        alias: str | None = None,
        wrapper_cls: type[ValueWrapper] = ValueWrapper,
    ):
        super().__init__(alias)
        self.base_query = base_query
        self._set_operation = [(set_operation, set_operation_query)]
        self._orderbys = []

        self._limit = None
        self._offset = None

        self._wrapper_cls = wrapper_cls

    @builder
    def orderby(self, *fields: Field, **kwargs: Any) -> None:
        pass

    @builder
    def limit(self, limit: int) -> None:
        pass

    @builder
    def offset(self, offset: int) -> None:
        pass

    @builder
    def union(self, other: Selectable) -> None:
        pass

    @builder
    def union_all(self, other: Selectable) -> None:
        pass

    @builder
    def intersect(self, other: Selectable) -> None:
        pass

    @builder
    def except_of(self, other: Selectable) -> None:
        pass

    @builder
    def minus(self, other: Selectable) -> None:
        pass

    def __add__(self, other: Selectable) -> _SetOperation:
        return self.union(other)

    def __mul__(self, other: Selectable) -> _SetOperation:
        return self.union_all(other)

    def __sub__(self, other: QueryBuilder) -> _SetOperation:
        return self.minus(other)

    def __str__(self) -> str:
        return self.get_sql()

    def get_sql(self, with_alias: bool = False, subquery: bool = False, **kwargs: Any) -> str:
        pass

    def _orderby_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        """
        Produces the ORDER BY part of the query.  This is a list of fields and possibly their directionality, ASC or
        DESC. The clauses are stored in the query under self._orderbys as a list of tuples containing the field and
        directionality (which can be None).

        If an order by field is used in the select clause, determined by a matching , then the ORDER BY clause will use
        the alias, otherwise the field will be rendered as SQL.
        """
        pass

    def _offset_sql(self) -> str:
        pass

    def _limit_sql(self) -> str:
        pass


class QueryBuilder(Selectable, Term):
    """
    Query Builder is the main class in pypika which stores the state of a query and offers functions which allow the
    state to be branched immutably.
    """

    QUOTE_CHAR = '"'
    SECONDARY_QUOTE_CHAR = "'"
    ALIAS_QUOTE_CHAR = None
    QUERY_ALIAS_QUOTE_CHAR = None
    QUERY_CLS = Query

    def __init__(
        self,
        dialect: Dialects | None = None,
        wrap_set_operation_queries: bool = True,
        wrapper_cls: type[ValueWrapper] = ValueWrapper,
        immutable: bool = True,
        as_keyword: bool = False,
    ):
        super().__init__(None)

        self._from = []
        self._insert_table = None
        self._update_table = None
        self._delete_from = False
        self._replace = False

        self._with = []
        self._selects = []
        self._force_indexes = []
        self._use_indexes = []
        self._columns = []
        self._values = []
        self._distinct = False
        self._ignore = False

        self._for_update = False

        self._wheres = None
        self._prewheres = None
        self._groupbys = []
        self._with_totals = False
        self._havings = None
        self._qualifys = None
        self._orderbys = []
        self._joins = []
        self._unions = []
        self._using = []

        self._limit = None
        self._offset = None

        self._updates = []

        self._select_star = False
        self._select_star_tables = set()
        self._mysql_rollup = False
        self._select_into = False

        self._subquery_count = 0
        self._foreign_table = False

        self.dialect = dialect
        self.as_keyword = as_keyword
        self.wrap_set_operation_queries = wrap_set_operation_queries

        self._wrapper_cls = wrapper_cls

        self.immutable = immutable

    def __copy__(self) -> QueryBuilder:
        newone = type(self).__new__(type(self))
        newone.__dict__.update(self.__dict__)
        newone._select_star_tables = copy(self._select_star_tables)
        newone._from = copy(self._from)
        newone._with = copy(self._with)
        newone._selects = copy(self._selects)
        newone._columns = copy(self._columns)
        newone._values = copy(self._values)
        newone._groupbys = copy(self._groupbys)
        newone._orderbys = copy(self._orderbys)
        newone._joins = copy(self._joins)
        newone._unions = copy(self._unions)
        newone._updates = copy(self._updates)
        newone._force_indexes = copy(self._force_indexes)
        newone._use_indexes = copy(self._use_indexes)
        return newone

    @builder
    def from_(self, selectable: Selectable | Query | str) -> None:
        """
        Adds a table to the query. This function can only be called once and will raise an AttributeError if called a
        second time.

        :param selectable:
            Type: ``Table``, ``Query``, or ``str``

            When a ``str`` is passed, a table with the name matching the ``str`` value is used.

        :returns
            A copy of the query with the table added.
        """

        self._from.append(Table(selectable) if isinstance(selectable, str) else selectable)

        if isinstance(selectable, (QueryBuilder, _SetOperation)) and selectable.alias is None:
            if isinstance(selectable, QueryBuilder):
                sub_query_count = selectable._subquery_count
            else:
                sub_query_count = 0

            sub_query_count = max(self._subquery_count, sub_query_count)
            selectable.alias = "sq%d" % sub_query_count
            self._subquery_count = sub_query_count + 1

    @builder
    def replace_table(self, current_table: Table | None, new_table: Table | None) -> None:
        """
        Replaces all occurrences of the specified table with the new table. Useful when reusing fields across
        queries.

        :param current_table:
            The table instance to be replaces.
        :param new_table:
            The table instance to replace with.
        :return:
            A copy of the query with the tables replaced.
        """
        pass

    @builder
    def with_(self, selectable: Selectable, name: str) -> None:
        pass

    @builder
    def into(self, table: str | Table) -> None:
        pass

    @builder
    def select(self, *terms: Any) -> None:
        for term in terms:
            if isinstance(term, Field):
                self._select_field(term)
            elif isinstance(term, str):
                self._select_field_str(term)
            elif isinstance(term, (Function, ArithmeticExpression)):
                self._select_other(term)
            else:
                self._select_other(self.wrap_constant(term, wrapper_cls=self._wrapper_cls))

    @builder
    def delete(self) -> None:
        pass

    @builder
    def update(self, table: str | Table) -> None:
        pass

    @builder
    def columns(self, *terms: Any) -> None:
        pass

    @builder
    def insert(self, *terms: Any) -> None:
        pass

    @builder
    def replace(self, *terms: Any) -> None:
        pass

    @builder
    def force_index(self, term: str | Index, *terms: str | Index) -> None:
        pass

    @builder
    def use_index(self, term: str | Index, *terms: str | Index) -> None:
        pass

    @builder
    def distinct(self) -> None:
        pass

    @builder
    def for_update(self) -> None:
        pass

    @builder
    def ignore(self) -> None:
        pass

    @builder
    def prewhere(self, criterion: Criterion) -> None:
        pass

    @builder
    def where(self, criterion: Term | EmptyCriterion) -> None:
        pass

    @builder
    def having(self, criterion: Term | EmptyCriterion) -> None:
        pass

    @builder
    def qualify(self, criterion: Term | EmptyCriterion) -> None:
        pass

    @builder
    def groupby(self, *terms: str | int | Term) -> None:
        pass

    @builder
    def with_totals(self) -> None:
        pass

    @builder
    def rollup(self, *terms: list | tuple | set | Term, **kwargs: Any) -> None:
        pass

    @builder
    def orderby(self, *fields: Any, **kwargs: Any) -> None:
        pass

    @builder
    def join(
        self, item: Table | QueryBuilder | AliasedQuery | Selectable, how: JoinType = JoinType.inner
    ) -> Joiner[Self]:
        pass

    def inner_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def left_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def left_outer_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def right_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def right_outer_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def outer_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def full_outer_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def cross_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    def hash_join(self, item: Table | QueryBuilder | AliasedQuery) -> Joiner[Self]:
        pass

    @builder
    def limit(self, limit: int) -> None:
        pass

    @builder
    def offset(self, offset: int) -> None:
        pass

    @builder
    def union(self, other: QueryBuilder) -> _SetOperation:
        pass

    @builder
    def union_all(self, other: QueryBuilder) -> _SetOperation:
        pass

    @builder
    def intersect(self, other: QueryBuilder) -> _SetOperation:
        pass

    @builder
    def except_of(self, other: QueryBuilder) -> _SetOperation:
        pass

    @builder
    def minus(self, other: QueryBuilder) -> _SetOperation:
        pass

    @builder
    def set(self, field: Field | str, value: Any) -> None:
        pass

    def __add__(self, other: QueryBuilder) -> _SetOperation:
        return self.union(other)

    def __mul__(self, other: QueryBuilder) -> _SetOperation:
        return self.union_all(other)

    def __sub__(self, other: QueryBuilder) -> _SetOperation:
        return self.minus(other)

    @builder
    def slice(self, slice: slice) -> None:
        pass

    def __getitem__(self, item: Any) -> QueryBuilder | Field:
        if not isinstance(item, slice):
            return super().__getitem__(item)
        return self.slice(item)

    @staticmethod
    def _list_aliases(field_set: Sequence[Field], quote_char: str | None = None) -> list[str]:
        pass

    def _select_field_str(self, term: str) -> None:
        if 0 == len(self._from):
            raise QueryException(f"Cannot select {term}, no FROM table specified.")

        if term == "*":
            self._select_star = True
            self._selects = [Star()]
            return

        self._select_field(Field(term, table=self._from[0]))

    def _select_field(self, term: Field) -> None:
        if self._select_star:
            # Do not add select terms after a star is selected
            return

        if term.table in self._select_star_tables:
            # Do not add select terms for table after a table star is selected
            return

        if isinstance(term, Star):
            self._selects = [
                select for select in self._selects if not hasattr(select, "table") or term.table != select.table
            ]
            self._select_star_tables.add(term.table)

        self._selects.append(term)

    def _select_other(self, function: Function) -> None:
        self._selects.append(function)

    def fields_(self) -> list[Field]:
        # Don't return anything here. Subqueries have their own fields.
        pass

    def do_join(self, join: Join) -> None:
        pass

    def is_joined(self, table: Table) -> bool:
        pass

    def _validate_table(self, term: Term) -> bool:
        """
        Returns False if the term references a table not already part of the
        FROM clause or JOINS and True otherwise.
        """
        pass

    def _tag_subquery(self, subquery: QueryBuilder) -> None:
        pass

    def _apply_terms(self, *terms: Any) -> None:
        """
        Handy function for INSERT and REPLACE statements in order to check if
        terms are introduced and how append them to `self._values`
        """
        pass

    def __str__(self) -> str:
        return self.get_sql(dialect=self.dialect)

    def __repr__(self) -> str:
        return self.__str__()

    def __eq__(self, other: QueryBuilder) -> bool:
        if not isinstance(other, QueryBuilder):
            return False

        if not self.alias == other.alias:
            return False

        return True

    def __ne__(self, other: QueryBuilder) -> bool:
        return not self.__eq__(other)

    def __hash__(self) -> int:
        return hash(self.alias) + sum(hash(clause) for clause in self._from)

    def _set_kwargs_defaults(self, kwargs: dict) -> None:
        pass

    def get_sql(self, with_alias: bool = False, subquery: bool = False, **kwargs: Any) -> str:
        pass

    def _apply_pagination(self, querystring: str, **kwargs) -> str:
        pass

    def _with_sql(self, **kwargs: Any) -> str:
        pass

    def _distinct_sql(self, **kwargs: Any) -> str:
        pass

    def _for_update_sql(self, **kwargs) -> str:
        pass

    def _select_sql(self, **kwargs: Any) -> str:
        pass

    def _insert_sql(self, **kwargs: Any) -> str:
        pass

    def _replace_sql(self, **kwargs: Any) -> str:
        pass

    @staticmethod
    def _delete_sql(**kwargs: Any) -> str:
        pass

    def _update_sql(self, **kwargs: Any) -> str:
        pass

    def _columns_sql(self, with_namespace: bool = False, **kwargs: Any) -> str:
        """
        SQL for Columns clause for INSERT queries
        :param with_namespace:
            Remove from kwargs, never format the column terms with namespaces since only one table can be inserted into
        """
        pass

    def _values_sql(self, **kwargs: Any) -> str:
        pass

    def _into_sql(self, **kwargs: Any) -> str:
        pass

    def _from_sql(self, with_namespace: bool = False, **kwargs: Any) -> str:
        pass

    def _using_sql(self, with_namespace: bool = False, **kwargs: Any) -> str:
        pass

    def _force_index_sql(self, **kwargs: Any) -> str:
        pass

    def _use_index_sql(self, **kwargs: Any) -> str:
        pass

    def _prewhere_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        pass

    def _where_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        pass

    def _group_sql(
        self,
        quote_char: str | None = None,
        alias_quote_char: str | None = None,
        groupby_alias: bool = True,
        **kwargs: Any,
    ) -> str:
        """
        Produces the GROUP BY part of the query.  This is a list of fields. The clauses are stored in the query under
        self._groupbys as a list fields.

        If an groupby field is used in the select clause,
        determined by a matching alias, and the groupby_alias is set True
        then the GROUP BY clause will use the alias,
        otherwise the entire field will be rendered as SQL.
        """
        pass

    def _orderby_sql(
        self,
        quote_char: str | None = None,
        alias_quote_char: str | None = None,
        orderby_alias: bool = True,
        **kwargs: Any,
    ) -> str:
        """
        Produces the ORDER BY part of the query.  This is a list of fields and possibly their directionality, ASC or
        DESC. The clauses are stored in the query under self._orderbys as a list of tuples containing the field and
        directionality (which can be None).

        If an order by field is used in the select clause,
        determined by a matching, and the orderby_alias
        is set True then the ORDER BY clause will use
        the alias, otherwise the field will be rendered as SQL.
        """
        pass

    def _rollup_sql(self) -> str:
        pass

    def _having_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        pass

    def _qualify_sql(self, quote_char: str | None = None, **kwargs: Any) -> str:
        pass

    def _offset_sql(self) -> str:
        pass

    def _limit_sql(self) -> str:
        pass

    def _set_sql(self, **kwargs: Any) -> str:
        pass

    def pipe(self, func, *args, **kwargs):
        """Call a function on the current object and return the result.

        Example usage:

        .. code-block:: python

            from pypika import Query, functions as fn
            from pypika.queries import QueryBuilder

            def rows_by_group(query: QueryBuilder, *groups) -> QueryBuilder:
                return (
                    query
                    .select(*groups, fn.Count("*").as_("n_rows"))
                    .groupby(*groups)
                )

            base_query = Query.from_("table")

            col1_agg = base_query.pipe(rows_by_group, "col1")
            col2_agg = base_query.pipe(rows_by_group, "col2")
            col1_col2_agg = base_query.pipe(rows_by_group, "col1", "col2")

        Makes chaining functions together easier, especially when the functions are
        defined elsewhere. For example, you could define a function that filters
        rows by a date range and then group by a set of columns:


        .. code-block:: python

            from datetime import datetime, timedelta

            from pypika import Field

            def days_since(query: QueryBuilder, n_days: int) -> QueryBuilder:
                return (
                    query
                    .where("date" > fn.Date(datetime.now().date() - timedelta(days=n_days)))
                )

            (
                base_query
                .pipe(days_since, n_days=7)
                .pipe(rows_by_group, "col1", "col2")
            )
        """
        pass


class Joiner(Generic[QB]):
    def __init__(self, query: QB, item: Table | QueryBuilder | AliasedQuery, how: JoinType, type_label: str) -> None:
        self.query = query
        self.item = item
        self.how = how
        self.type_label = type_label

    def on(self, criterion: Criterion | None, collate: str | None = None) -> QB:
        pass

    def on_field(self, *fields: Any) -> QB:
        pass

    def using(self, *fields: Any) -> QB:
        pass

    def cross(self) -> QB:
        """Return cross join"""
        pass


class Join:
    def __init__(self, item: Term, how: JoinType) -> None:
        self.item = item
        self.how = how

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def validate(self, _from: Sequence[Table], _joins: Sequence[Table]) -> None:
        pass

    @builder
    def replace_table(self, current_table: Table | None, new_table: Table | None) -> None:
        """
        Replaces all occurrences of the specified table with the new table. Useful when reusing
        fields across queries.

        :param current_table:
            The table to be replaced.
        :param new_table:
            The table to replace with.
        :return:
            A copy of the join with the tables replaced.
        """
        pass


class JoinOn(Join):
    def __init__(self, item: Term, how: JoinType, criteria: QueryBuilder, collate: str | None = None) -> None:
        super().__init__(item, how)
        self.criterion = criteria
        self.collate = collate

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def validate(self, _from: Sequence[Table], _joins: Sequence[Table]) -> None:
        pass

    @builder
    def replace_table(self, current_table: Table | None, new_table: Table | None) -> None:
        """
        Replaces all occurrences of the specified table with the new table. Useful when reusing
        fields across queries.

        :param current_table:
            The table to be replaced.
        :param new_table:
            The table to replace with.
        :return:
            A copy of the join with the tables replaced.
        """
        pass


class JoinUsing(Join):
    def __init__(self, item: Term, how: JoinType, fields: Sequence[Field]) -> None:
        super().__init__(item, how)
        self.fields = fields

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def validate(self, _from: Sequence[Table], _joins: Sequence[Table]) -> None:
        pass

    @builder
    def replace_table(self, current_table: Table | None, new_table: Table | None) -> None:
        """
        Replaces all occurrences of the specified table with the new table. Useful when reusing
        fields across queries.

        :param current_table:
            The table to be replaced.
        :param new_table:
            The table to replace with.
        :return:
            A copy of the join with the tables replaced.
        """
        pass


class CreateQueryBuilder:
    """
    Query builder used to build CREATE queries.
    """

    QUOTE_CHAR = '"'
    SECONDARY_QUOTE_CHAR = "'"
    ALIAS_QUOTE_CHAR = None
    QUERY_CLS = Query

    def __init__(self, dialect: Dialects | None = None) -> None:
        self._create_table = None
        self._temporary = False
        self._unlogged = False
        self._as_select = None
        self._columns = []
        self._period_fors = []
        self._with_system_versioning = False
        self._primary_key = None
        self._uniques = []
        self._if_not_exists = False
        self.dialect = dialect
        self._foreign_key = None
        self._foreign_key_reference_table = None
        self._foreign_key_reference = None
        self._foreign_key_on_update: ReferenceOption = None
        self._foreign_key_on_delete: ReferenceOption = None

    def _set_kwargs_defaults(self, kwargs: dict) -> None:
        pass

    @builder
    def create_table(self, table: Table | str) -> None:
        """
        Creates the table.

        :param table:
            An instance of a Table object or a string table name.

        :raises AttributeError:
            If the table is already created.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def temporary(self) -> None:
        """
        Makes the table temporary.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def unlogged(self) -> None:
        """
        Makes the table unlogged.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def with_system_versioning(self) -> None:
        """
        Adds system versioning.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def columns(self, *columns: str | tuple[str, str] | Column) -> None:
        """
        Adds the columns.

        :param columns:
            Type:  Union[str, TypedTuple[str, str], Column]

            A list of columns.

        :raises AttributeError:
            If the table is an as_select table.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def period_for(self, name, start_column: str | Column, end_column: str | Column) -> None:
        """
        Adds a PERIOD FOR clause.

        :param name:
            The period name.

        :param start_column:
            The column that starts the period.

        :param end_column:
            The column that ends the period.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def unique(self, *columns: str | Column) -> None:
        """
        Adds a UNIQUE constraint.

        :param columns:
            Type:  Union[str, Column]

            A list of columns.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def primary_key(self, *columns: str | Column) -> None:
        """
        Adds a primary key constraint.

        :param columns:
            Type:  Union[str, Column]

            A list of columns.

        :raises AttributeError:
            If the primary key is already defined.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def foreign_key(
        self,
        columns: list[str | Column],
        reference_table: str | Table,
        reference_columns: list[str | Column],
        on_delete: ReferenceOption = None,
        on_update: ReferenceOption = None,
    ) -> None:
        """
        Adds a foreign key constraint.

        :param columns:
            Type:  List[Union[str, Column]]

            A list of foreign key columns.

        :param reference_table:
            Type: Union[str, Table]

            The parent table name.

        :param reference_columns:
            Type: List[Union[str, Column]]

            Parent key columns.

        :param on_delete:
            Type: ReferenceOption

            Delete action.

        :param on_update:
            Type: ReferenceOption

            Update option.

        :raises AttributeError:
            If the foreign key is already defined.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def as_select(self, query_builder: QueryBuilder) -> None:
        """
        Creates the table from a select statement.

        :param query_builder:
            The query.

        :raises AttributeError:
            If columns have been defined for the table.

        :return:
            CreateQueryBuilder.
        """
        pass

    @builder
    def if_not_exists(self) -> None:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        """
        Gets the sql statement string.

        :return: The create table statement.
        :rtype: str
        """
        pass

    def _create_table_sql(self, **kwargs: Any) -> str:
        pass

    def _table_options_sql(self, **kwargs) -> str:
        pass

    def _column_clauses(self, **kwargs) -> list[str]:
        pass

    def _period_for_clauses(self, **kwargs) -> list[str]:
        pass

    def _unique_key_clauses(self, **kwargs) -> list[str]:
        pass

    def _primary_key_clause(self, **kwargs) -> str:
        pass

    def _foreign_key_clause(self, **kwargs) -> str:
        pass

    def _body_sql(self, **kwargs) -> str:
        pass

    def _as_select_sql(self, **kwargs: Any) -> str:
        pass

    def _prepare_columns_input(self, columns: list[str | Column]) -> list[Column]:
        pass

    def __str__(self) -> str:
        return self.get_sql()

    def __repr__(self) -> str:
        return self.__str__()


class CreateIndexBuilder:
    def __init__(self) -> None:
        self._index = None
        self._columns = []
        self._table = None
        self._wheres = None
        self._is_unique = False
        self._if_not_exists = False

    @builder
    def create_index(self, index: str | Index) -> None:
        pass

    @builder
    def columns(self, *columns: str | tuple[str, str] | Column) -> None:
        pass

    @builder
    def on(self, table: Table | str) -> None:
        pass

    @builder
    def where(self, criterion: Term | EmptyCriterion) -> None:
        """
        Partial index where clause.
        """
        pass

    @builder
    def unique(self) -> None:
        pass

    @builder
    def if_not_exists(self) -> None:
        pass

    def get_sql(self) -> str:
        pass

    def __str__(self) -> str:
        return self.get_sql()

    def __repr__(self) -> str:
        return self.__str__()


class DropQueryBuilder:
    """
    Query builder used to build DROP queries.
    """

    QUOTE_CHAR = '"'
    SECONDARY_QUOTE_CHAR = "'"
    ALIAS_QUOTE_CHAR = None
    QUERY_CLS = Query

    def __init__(self, dialect: Dialects | None = None) -> None:
        self._drop_target_kind = None
        self._drop_target: Database | Table | str = ""
        self._if_exists = None
        self.dialect = dialect

    def _set_kwargs_defaults(self, kwargs: dict) -> None:
        pass

    @builder
    def drop_database(self, database: Database | str) -> None:
        pass

    @builder
    def drop_table(self, table: Table | str) -> None:
        pass

    @builder
    def drop_user(self, user: str) -> None:
        pass

    @builder
    def drop_view(self, view: str) -> None:
        pass

    @builder
    def drop_index(self, index: str) -> None:
        pass

    @builder
    def if_exists(self) -> None:
        pass

    def _set_target(self, kind: str, target: Database | Table | str) -> None:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def __str__(self) -> str:
        return self.get_sql()

    def __repr__(self) -> str:
        return self.__str__()
