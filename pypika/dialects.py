from __future__ import annotations

import itertools
import warnings
from copy import copy
from typing import Any

from pypika.enums import Dialects
from pypika.queries import (
    CreateQueryBuilder,
    Database,
    DropQueryBuilder,
    Query,
    QueryBuilder,
    Selectable,
    Table,
)
from pypika.terms import (
    ArithmeticExpression,
    Criterion,
    EmptyCriterion,
    Field,
    Function,
    NullCriterion,
    Star,
    Term,
    ValueWrapper,
)
from pypika.utils import QueryException, builder, format_alias_sql, format_quotes


class SnowflakeQuery(Query):
    """
    Defines a query class for use with Snowflake.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> SnowflakeQueryBuilder:
        return SnowflakeQueryBuilder(**kwargs)

    @classmethod
    def create_table(cls, table: str | Table) -> SnowflakeCreateQueryBuilder:
        pass

    @classmethod
    def drop_table(cls, table: str | Table) -> SnowflakeDropQueryBuilder:
        pass


class SnowflakeQueryBuilder(QueryBuilder):
    QUOTE_CHAR = None
    ALIAS_QUOTE_CHAR = '"'
    QUERY_ALIAS_QUOTE_CHAR = ''
    QUERY_CLS = SnowflakeQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.SNOWFLAKE, **kwargs)


class SnowflakeCreateQueryBuilder(CreateQueryBuilder):
    QUOTE_CHAR = None
    QUERY_CLS = SnowflakeQuery

    def __init__(self) -> None:
        super().__init__(dialect=Dialects.SNOWFLAKE)


class SnowflakeDropQueryBuilder(DropQueryBuilder):
    QUOTE_CHAR = None
    QUERY_CLS = SnowflakeQuery

    def __init__(self) -> None:
        super().__init__(dialect=Dialects.SNOWFLAKE)


class MySQLQuery(Query):
    """
    Defines a query class for use with MySQL.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> MySQLQueryBuilder:
        return MySQLQueryBuilder(**kwargs)

    @classmethod
    def load(cls, fp: str) -> MySQLLoadQueryBuilder:
        pass

    @classmethod
    def create_table(cls, table: str | Table) -> MySQLCreateQueryBuilder:
        pass

    @classmethod
    def drop_table(cls, table: str | Table) -> MySQLDropQueryBuilder:
        pass


class MySQLQueryBuilder(QueryBuilder):
    QUOTE_CHAR = "`"
    QUERY_CLS = MySQLQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.MYSQL, **kwargs)
        self._duplicate_updates = []
        self._ignore_duplicates = False
        self._modifiers = []

        self._for_update_nowait = False
        self._for_update_skip_locked = False
        self._for_update_of = set()

    def __copy__(self) -> MySQLQueryBuilder:
        newone = super().__copy__()
        newone._duplicate_updates = copy(self._duplicate_updates)
        newone._ignore_duplicates = copy(self._ignore_duplicates)
        return newone

    @builder
    def for_update(self, nowait: bool = False, skip_locked: bool = False, of: tuple[str, ...] = ()) -> None:
        pass

    @builder
    def on_duplicate_key_update(self, field: Field | str, value: Any) -> None:
        pass

    @builder
    def on_duplicate_key_ignore(self) -> None:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        pass

    def _for_update_sql(self, **kwargs) -> str:
        pass

    def _on_duplicate_key_update_sql(self, **kwargs: Any) -> str:
        pass

    def _on_duplicate_key_ignore_sql(self) -> str:
        pass

    @builder
    def modifier(self, value: str) -> None:
        """
        Adds a modifier such as SQL_CALC_FOUND_ROWS to the query.
        https://dev.mysql.com/doc/refman/5.7/en/select.html

        :param value: The modifier value e.g. SQL_CALC_FOUND_ROWS
        """
        pass

    def _select_sql(self, **kwargs: Any) -> str:
        """
        Overridden function to generate the SELECT part of the SQL statement,
        with the addition of the a modifier if present.
        """
        pass


class MySQLLoadQueryBuilder:
    QUERY_CLS = MySQLQuery

    def __init__(self) -> None:
        self._load_file = None
        self._into_table = None

    @builder
    def load(self, fp: str) -> None:
        pass

    @builder
    def into(self, table: str | Table) -> None:
        pass

    def get_sql(self, *args: Any, **kwargs: Any) -> str:
        pass

    def _load_file_sql(self, **kwargs: Any) -> str:
        pass

    def _into_table_sql(self, **kwargs: Any) -> str:
        pass

    def _options_sql(self, **kwargs: Any) -> str:
        pass

    def __str__(self) -> str:
        return self.get_sql()


class MySQLCreateQueryBuilder(CreateQueryBuilder):
    QUOTE_CHAR = "`"


class MySQLDropQueryBuilder(DropQueryBuilder):
    QUOTE_CHAR = "`"


class VerticaQuery(Query):
    """
    Defines a query class for use with Vertica.
    """

    @classmethod
    def _builder(cls, **kwargs) -> VerticaQueryBuilder:
        return VerticaQueryBuilder(**kwargs)

    @classmethod
    def from_file(cls, fp: str) -> VerticaCopyQueryBuilder:
        pass

    @classmethod
    def create_table(cls, table: str | Table) -> VerticaCreateQueryBuilder:
        pass


class VerticaQueryBuilder(QueryBuilder):
    QUERY_CLS = VerticaQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.VERTICA, **kwargs)
        self._hint = None

    @builder
    def hint(self, label: str) -> None:
        pass

    def get_sql(self, *args: Any, **kwargs: Any) -> str:
        pass


class VerticaCreateQueryBuilder(CreateQueryBuilder):
    QUERY_CLS = VerticaQuery

    def __init__(self) -> None:
        super().__init__(dialect=Dialects.VERTICA)
        self._local = False
        self._preserve_rows = False

    @builder
    def local(self) -> None:
        pass

    @builder
    def preserve_rows(self) -> None:
        pass

    def _create_table_sql(self, **kwargs: Any) -> str:
        pass

    def _table_options_sql(self, **kwargs) -> str:
        pass

    def _as_select_sql(self, **kwargs: Any) -> str:
        pass

    def _preserve_rows_sql(self) -> str:
        pass


class VerticaCopyQueryBuilder:
    QUERY_CLS = VerticaQuery

    def __init__(self) -> None:
        self._copy_table = None
        self._from_file = None

    @builder
    def from_file(self, fp: str) -> None:
        pass

    @builder
    def copy_(self, table: str | Table) -> None:
        pass

    def get_sql(self, *args: Any, **kwargs: Any) -> str:
        pass

    def _copy_table_sql(self, **kwargs: Any) -> str:
        pass

    def _from_file_sql(self, **kwargs: Any) -> str:
        pass

    def _options_sql(self, **kwargs: Any) -> str:
        pass

    def __str__(self) -> str:
        return self.get_sql()


class FetchNextAndOffsetRowsQueryBuilder(QueryBuilder):
    def _limit_sql(self) -> str:
        pass

    def _offset_sql(self) -> str:
        pass

    @builder
    def fetch_next(self, limit: int) -> None:
        pass


class OracleQuery(Query):
    """
    Defines a query class for use with Oracle.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> OracleQueryBuilder:
        return OracleQueryBuilder(**kwargs)


class OracleQueryBuilder(FetchNextAndOffsetRowsQueryBuilder):
    QUOTE_CHAR = None
    QUERY_CLS = OracleQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.ORACLE, **kwargs)

    def get_sql(self, *args: Any, **kwargs: Any) -> str:
        # Oracle does not support group by a field alias
        # Note: set directly in kwargs as they are re-used down the tree in the case of subqueries!
        pass

    def _apply_pagination(self, querystring: str, **kwargs) -> str:
        # Note: Overridden as Oracle specifies offset before the fetch next limit
        pass


class PostgreSQLQuery(Query):
    """
    Defines a query class for use with PostgreSQL.
    """

    @classmethod
    def _builder(cls, **kwargs) -> PostgreSQLQueryBuilder:
        return PostgreSQLQueryBuilder(**kwargs)


class PostgreSQLQueryBuilder(QueryBuilder):
    ALIAS_QUOTE_CHAR = '"'
    QUERY_CLS = PostgreSQLQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.POSTGRESQL, **kwargs)
        self._returns = []
        self._return_star = False

        self._on_conflict = False
        self._on_conflict_fields = []
        self._on_conflict_do_nothing = False
        self._on_conflict_do_updates = []
        self._on_conflict_wheres = None
        self._on_conflict_do_update_wheres = None

        self._distinct_on = []

        self._for_update_nowait = False
        self._for_update_skip_locked = False
        self._for_update_of = set()

    def __copy__(self) -> PostgreSQLQueryBuilder:
        newone = super().__copy__()
        newone._returns = copy(self._returns)
        newone._on_conflict_do_updates = copy(self._on_conflict_do_updates)
        return newone

    @builder
    def distinct_on(self, *fields: str | Term) -> None:
        pass

    @builder
    def for_update(self, nowait: bool = False, skip_locked: bool = False, of: tuple[str, ...] = ()) -> QueryBuilder:
        pass

    @builder
    def on_conflict(self, *target_fields: str | Term) -> None:
        pass

    @builder
    def do_nothing(self) -> None:
        pass

    @builder
    def do_update(self, update_field: str | Field, update_value: Any | None = None) -> None:
        pass

    @builder
    def where(self, criterion: Criterion) -> None:
        pass

    @builder
    def using(self, table: Selectable | str) -> None:
        pass

    def _distinct_sql(self, **kwargs: Any) -> str:
        pass

    def _conflict_field_str(self, term: str) -> Field | None:
        pass

    def _on_conflict_sql(self, **kwargs: Any) -> str:
        pass

    def _for_update_sql(self, **kwargs) -> str:
        pass

    def _on_conflict_action_sql(self, **kwargs: Any) -> str:
        pass

    @builder
    def returning(self, *terms: Any) -> None:
        pass

    def _validate_returning_term(self, term: Term) -> None:
        pass

    def _set_returns_for_star(self) -> None:
        pass

    def _return_field(self, term: str | Field) -> None:
        pass

    def _return_field_str(self, term: str | Field) -> None:
        pass

    def _return_other(self, function: Term) -> None:
        pass

    def _returning_sql(self, **kwargs: Any) -> str:
        pass

    def get_sql(self, with_alias: bool = False, subquery: bool = False, **kwargs: Any) -> str:
        pass


class RedshiftQuery(Query):
    """
    Defines a query class for use with Amazon Redshift.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> RedShiftQueryBuilder:
        return RedShiftQueryBuilder(dialect=Dialects.REDSHIFT, **kwargs)


class RedShiftQueryBuilder(QueryBuilder):
    QUERY_CLS = RedshiftQuery


class MSSQLQuery(Query):
    """
    Defines a query class for use with Microsoft SQL Server.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> MSSQLQueryBuilder:
        return MSSQLQueryBuilder(**kwargs)


class MSSQLQueryBuilder(FetchNextAndOffsetRowsQueryBuilder):
    QUERY_CLS = MSSQLQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.MSSQL, **kwargs)
        self._top: int | None = None
        self._top_with_ties: bool = False
        self._top_percent: bool = False

    @builder
    def top(self, value: str | int, percent: bool = False, with_ties: bool = False) -> None:
        """
        Implements support for simple TOP clauses.
        https://docs.microsoft.com/en-us/sql/t-sql/queries/top-transact-sql?view=sql-server-2017
        """
        pass

    def _apply_pagination(self, querystring: str, **kwargs) -> str:
        # Note: Overridden as MSSQL specifies offset before the fetch next limit
        pass

    def get_sql(self, *args: Any, **kwargs: Any) -> str:
        # MSSQL does not support group by a field alias.
        # Note: set directly in kwargs as they are re-used down the tree in the case of subqueries!
        pass

    def _top_sql(self) -> str:
        pass

    def _select_sql(self, **kwargs: Any) -> str:
        pass


class ClickHouseQuery(Query):
    """
    Defines a query class for use with Yandex ClickHouse.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> ClickHouseQueryBuilder:
        return ClickHouseQueryBuilder(
            dialect=Dialects.CLICKHOUSE, wrap_set_operation_queries=False, as_keyword=True, **kwargs
        )

    @classmethod
    def drop_database(self, database: Database | str) -> ClickHouseDropQueryBuilder:
        pass

    @classmethod
    def drop_table(self, table: Table | str) -> ClickHouseDropQueryBuilder:
        pass

    @classmethod
    def drop_dictionary(self, dictionary: str) -> ClickHouseDropQueryBuilder:
        pass

    @classmethod
    def drop_quota(self, quota: str) -> ClickHouseDropQueryBuilder:
        pass

    @classmethod
    def drop_user(self, user: str) -> ClickHouseDropQueryBuilder:
        pass

    @classmethod
    def drop_view(self, view: str) -> ClickHouseDropQueryBuilder:
        pass


class ClickHouseQueryBuilder(QueryBuilder):
    QUERY_CLS = ClickHouseQuery

    _distinct_on: list[Term]
    _limit_by: tuple[int, int, list[Term]] | None

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._final = False
        self._sample = None
        self._sample_offset = None
        self._distinct_on = []
        self._limit_by = None

    def __copy__(self) -> ClickHouseQueryBuilder:
        newone = super().__copy__()
        newone._limit_by = copy(self._limit_by)
        return newone

    @builder
    def final(self) -> None:
        pass

    @builder
    def sample(self, sample: int, offset: int | None = None) -> None:
        pass

    @staticmethod
    def _delete_sql(**kwargs: Any) -> str:
        pass

    def _update_sql(self, **kwargs: Any) -> str:
        pass

    def _from_sql(self, with_namespace: bool = False, **kwargs: Any) -> str:
        pass

    def _set_sql(self, **kwargs: Any) -> str:
        pass

    @builder
    def distinct_on(self, *fields: str | Term) -> None:
        pass

    def _distinct_sql(self, **kwargs: Any) -> str:
        pass

    @builder
    def limit_by(self, n, *by: str | Term) -> None:
        pass

    @builder
    def limit_offset_by(self, n, offset, *by: str | Term) -> None:
        pass

    def _apply_pagination(self, querystring: str, **kwargs) -> str:
        # LIMIT BY isn't really a pagination per se but since we need
        # to add this to the query right before an actual LIMIT clause
        # this is good enough.
        pass

    def _limit_by_sql(self, **kwargs: Any) -> str:
        pass

    def replace_table(self, current_table: Table | None, new_table: Table | None) -> ClickHouseQueryBuilder:
        pass


class ClickHouseDropQueryBuilder(DropQueryBuilder):
    QUERY_CLS = ClickHouseQuery

    def __init__(self):
        super().__init__(dialect=Dialects.CLICKHOUSE)
        self._cluster_name = None

    @builder
    def drop_dictionary(self, dictionary: str) -> None:
        pass

    @builder
    def drop_quota(self, quota: str) -> None:
        pass

    @builder
    def on_cluster(self, cluster: str) -> None:
        pass

    def get_sql(self, **kwargs: Any) -> str:
        pass


class SQLLiteValueWrapper(ValueWrapper):
    def get_value_sql(self, **kwargs: Any) -> str:
        pass


class SQLLiteQuery(Query):
    """
    Defines a query class for use with Microsoft SQL Server.
    """

    @classmethod
    def _builder(cls, **kwargs: Any) -> SQLLiteQueryBuilder:
        return SQLLiteQueryBuilder(**kwargs)


class SQLLiteQueryBuilder(QueryBuilder):
    QUERY_CLS = SQLLiteQuery

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(dialect=Dialects.SQLLITE, wrapper_cls=SQLLiteValueWrapper, **kwargs)
        self._insert_or_replace = False

    @builder
    def insert_or_replace(self, *terms: Any) -> None:
        pass

    def _replace_sql(self, **kwargs: Any) -> str:
        pass


class JiraQuery(Query):
    """
    Defines a query class for use with Jira.
    """

    @classmethod
    def _builder(cls, **kwargs) -> JiraQueryBuilder:
        return JiraQueryBuilder(**kwargs)

    @classmethod
    def where(cls, *args, **kwargs) -> QueryBuilder:
        pass

    @classmethod
    def Table(cls, table_name: str = '', **_) -> JiraTable:
        """
        Convenience method for creating a JiraTable
        """
        del table_name
        return JiraTable()

    @classmethod
    def Tables(cls, *names: tuple[str, str] | str, **kwargs: Any) -> list[JiraTable]:
        """
        Convenience method for creating many JiraTable instances
        """
        del kwargs
        return [JiraTable() for _ in range(len(names))]


class JiraQueryBuilder(QueryBuilder):
    """
    Defines a main query builder class to produce JQL expression
    """

    QUOTE_CHAR = ""
    SECONDARY_QUOTE_CHAR = '"'
    QUERY_CLS = JiraQuery

    def __init__(self, **kwargs) -> None:
        super().__init__(dialect=Dialects.JIRA, **kwargs)
        self._from = [JiraTable()]
        self._selects = [Star()]
        self._select_star = True

    def get_sql(self, with_alias: bool = False, subquery: bool = False, **kwargs) -> str:
        pass

    def _from_sql(self, with_namespace: bool = False, **_: Any) -> str:
        """
        JQL doen't have from statements
        """
        pass

    def _select_sql(self, **_: Any) -> str:
        """
        JQL doen't have select statements
        """
        pass

    def _where_sql(self, quote_char=None, **kwargs: Any) -> str:
        pass


class JiraEmptyCriterion(NullCriterion):
    def get_sql(self, with_alias: bool = False, **kwargs: Any) -> str:
        pass


class JiraNotEmptyCriterion(JiraEmptyCriterion):
    def get_sql(self, with_alias: bool = False, **kwargs) -> str:
        pass


class JiraField(Field):
    def isempty(self) -> JiraEmptyCriterion:
        pass

    def notempty(self) -> JiraNotEmptyCriterion:
        pass


class JiraTable(Table):
    def __init__(self):
        super().__init__("issues")

    def field(self, name: str) -> JiraField:
        pass
