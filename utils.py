"""Көмекші функциялар: семестрді анықтау."""
import datetime as dt


def semester_of(day: dt.date) -> str:
    """Күн бойынша оқу жылы мен семестрді қайтарады.

    Мысал: 2026-қараша -> "2026-2027 күз", 2027-наурыз -> "2026-2027 көктем".
    """
    y, m = day.year, day.month
    if m >= 9:                      # қыркүйек - желтоқсан
        return f"{y}-{y + 1} күз"
    if m == 1:                      # қаңтар (күзгі семестрдің жалғасы)
        return f"{y - 1}-{y} күз"
    if m <= 6:                      # ақпан - маусым
        return f"{y - 1}-{y} көктем"
    return f"{y - 1}-{y} жаз"       # шілде - тамыз


def current_semester(today: dt.date | None = None) -> str:
    """Бүгінгі күнге сәйкес ағымдағы семестр."""
    return semester_of(today or dt.date.today())
