from net_info.ui.positioning import center_over_parent, centered_geometry


class FakeWindow:
    def __init__(self):
        self.updated = False
        self.geometry_value = None

    def update_idletasks(self):
        self.updated = True

    def winfo_reqwidth(self):
        return 200

    def winfo_reqheight(self):
        return 100

    def geometry(self, value):
        self.geometry_value = value


class FakeParent:
    def __init__(self, geometry):
        self._geometry = geometry

    def winfo_geometry(self):
        return self._geometry


def test_centered_geometry():
    assert centered_geometry("800x600+100+100", 200, 100) == (400, 350)
    assert centered_geometry("", 200, 100) == (0, 0)
    assert centered_geometry("garbage", 200, 100) == (0, 0)
    assert centered_geometry("100x100+0+0", 300, 300) == (0, 0)
    assert centered_geometry("400x400-10-20", 200, 100) == (90, 130)


def test_center_over_parent_calls_geometry():
    window = FakeWindow()
    center_over_parent(window, FakeParent("800x600+100+100"))
    assert window.updated
    assert window.geometry_value == "+400+350"

    window = FakeWindow()
    center_over_parent(window, FakeParent(""))
    assert window.geometry_value == "+0+0"
