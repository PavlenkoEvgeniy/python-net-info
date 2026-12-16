import pytest

from net_info.ui.table import Column, SortableTable


def _rows(table):
    return [tuple(table.tree.item(item, "values")) for item in table.tree.get_children()]


def test_sortable_table_sorting(tk_root):
    table = SortableTable(
        tk_root,
        [
            Column("name", "column.interface.name", 100),
            Column("mtu", "column.interface.mtu", 80, numeric=True),
        ],
    )
    table.pack()
    table.set_rows([("zeta", "100"), ("alpha", "20"), ("bad", "abc")])
    assert table.row_count() == 3
    assert _rows(table) == [("zeta", "100"), ("alpha", "20"), ("bad", "abc")]
    assert table.tree.heading("name", "text") == "Name"

    table.sort_by_key("name")
    assert _rows(table) == [("alpha", "20"), ("bad", "abc"), ("zeta", "100")]
    assert table.tree.heading("name", "text") == "Name ▲"

    table.sort_by_key("name")
    assert _rows(table) == [("zeta", "100"), ("bad", "abc"), ("alpha", "20")]
    assert table.tree.heading("name", "text") == "Name ▼"

    table.sort_by_key("mtu")
    assert _rows(table) == [("alpha", "20"), ("zeta", "100"), ("bad", "abc")]
    assert table.tree.heading("mtu", "text") == "MTU ▲"
    assert str(table.tree.column("mtu", "anchor")) == "e"
    assert str(table.tree.column("name", "anchor")) == "w"

    table.sort_by_key("mtu")
    assert _rows(table) == [("bad", "abc"), ("zeta", "100"), ("alpha", "20")]

    table.set_rows([("only", "1")])
    assert table.row_count() == 1
    assert _rows(table) == [("only", "1")]


def test_sort_by_unknown_key_raises(tk_root):
    table = SortableTable(tk_root, [Column("a", "column.summary.field")])
    with pytest.raises(KeyError):
        table.sort_by_key("missing")
