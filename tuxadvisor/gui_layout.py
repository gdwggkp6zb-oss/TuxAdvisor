"""Pixel sizing independent of Tk so it can also be tested headlessly."""


def row_height(regular_linespace, bold_linespace):
    """Leave enough vertical room for the larger font and visual spacing."""
    linespace = max(1, regular_linespace, bold_linespace)
    return max(22, linespace + max(6, (linespace + 3) // 4))
