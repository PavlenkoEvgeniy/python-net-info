from net_info.ui.positioning import center_over_parent, centered_origin


class FakeWindow:
    def __init__(self, mapped=False, root_x=None, root_y=None):
        self.updated = 0
        self.idletasks = 0
        self.geometry_values = []
        self.mapped = mapped
        self.root_x = root_x
        self.root_y = root_y

    def update_idletasks(self):
        self.idletasks += 1

    def update(self):
        self.updated += 1

    def winfo_reqwidth(self):
        return 200

    def winfo_reqheight(self):
        return 100

    def winfo_ismapped(self):
        return self.mapped

    def winfo_rootx(self):
        return self.root_x if self.root_x is not None else 0

    def winfo_rooty(self):
        return self.root_y if self.root_y is not None else 0

    def geometry(self, value):
        self.geometry_values.append(value)


class FakeParent:
    def __init__(self, width=800, height=600, x=100, y=100):
        self._width = width
        self._height = height
        self._x = x
        self._y = y

    def winfo_width(self):
        return self._width

    def winfo_height(self):
        return self._height

    def winfo_rootx(self):
        return self._x

    def winfo_rooty(self):
        return self._y


def test_centered_origin():
    assert centered_origin((800, 600), (200, 100)) == (300, 250)
    assert centered_origin((100, 100), (300, 300)) == (-100, -100)
    assert centered_origin((400, 400), (200, 100)) == (100, 150)


def test_center_over_parent_unmapped_sets_size_and_position():
    window = FakeWindow()
    parent = FakeParent()
    center_over_parent(window=window, parent=parent)
    assert window.idletasks == 1
    assert window.updated == 1
    assert window.geometry_values == ["200x100+400+350"]


def test_center_over_parent_explicit_size_and_negative_monitor():
    window = FakeWindow()
    parent = FakeParent(width=400, height=300, x=-1000, y=0)
    center_over_parent(window=window, parent=parent, width=100, height=50)
    assert window.geometry_values == ["100x50+-850+125"]


def test_center_over_parent_aligns_client_area_when_mapped():
    window = FakeWindow(mapped=True, root_x=410, root_y=350)
    parent = FakeParent()
    center_over_parent(window=window, parent=parent)
    assert window.geometry_values == [
        "200x100+400+350",
        "200x100+390+350",
    ]
    assert window.updated == 2


def test_center_over_parent_mapped_without_offset_keeps_one_geometry():
    window = FakeWindow(mapped=True, root_x=400, root_y=350)
    parent = FakeParent()
    center_over_parent(window=window, parent=parent)
    assert window.geometry_values == ["200x100+400+350"]
    assert window.updated == 1
