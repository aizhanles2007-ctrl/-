"""Бастапқы тест деректерін (seed) базаға енгізу."""
import datetime as dt

from sqlmodel import Session, select

from app.database.db import engine, init_db
from app.database.models import Instruction, InstructionType, Student, User
from app.security import hash_password
from app.utils import semester_of


def seed(force: bool = False) -> None:
    init_db()  # алдымен кестелерді жасаймыз
    with Session(engine) as session:
        if session.exec(select(User)).first() and not force:
            print("База бос емес — тест деректері қайта енгізілмейді.")
            return

        # 1) Пайдаланушылар
        manager = User(full_name="Омарова Гүлнар Қайратқызы", username="admin",
                       password_hash=hash_password("admin123"), role="manager")
        teacher = User(full_name="Серіков Руслан Талғатұлы", username="teacher",
                       password_hash=hash_password("teacher123"), role="teacher")

        # 2) Инструктаж түрлері
        types = [
            InstructionType(name="Кіріспе нұсқау", description="Зертханаға алғаш кіргенде"),
            InstructionType(name="Жұмыс орнындағы алғашқы нұсқау", description="Жабдықпен жұмыс алдында"),
            InstructionType(name="Қайталама нұсқау", description="Әр семестр басында"),
            InstructionType(name="Жоспардан тыс нұсқау", description="Ереже өзгерген немесе оқиға болғанда"),
        ]

        # 3) Студенттер
        students = [
            Student(full_name="Нұрланов Ержан Бекұлы", student_code="S2026001", group_name="ИС-21"),
            Student(full_name="Сәрсенбаева Алия Маратқызы", student_code="S2026002", group_name="ИС-21"),
            Student(full_name="Қасымов Дәулет Ермекұлы", student_code="S2026003", group_name="ИС-22"),
            Student(full_name="Ахметова Томирис Жанатқызы", student_code="S2026004", group_name="ИС-22"),
            Student(full_name="Тоқтаров Арман Серікұлы", student_code="S2026005", group_name="ИС-23"),
            Student(full_name="Жұмабаева Аружан Нұрланқызы", student_code="S2026006", group_name="ИС-23"),
        ]
        session.add_all([manager, teacher, *types, *students])
        session.commit()
        for obj in [manager, teacher, *types, *students]:
            session.refresh(obj)

        # 4) Журнал жазбалары (күндер бүгінге қатысты, сондықтан ағымдағы семестрге түседі)
        today = dt.date.today()

        def make(student, type_, days_ago, passed=True, who=manager, note=None):
            day = today - dt.timedelta(days=days_ago)
            return Instruction(student_id=student.id, type_id=type_.id, responsible_id=who.id,
                               held_on=day, semester=semester_of(day), passed=passed, note=note)

        session.add_all([
            make(students[0], types[2], 3),
            make(students[1], types[2], 4, who=teacher),
            make(students[2], types[0], 7, note="Жаңа студент"),
            make(students[3], types[1], 10, who=teacher),
            make(students[4], types[2], 2, passed=False, note="Тестен өтпеді, қайта тапсыру керек"),
            make(students[5], types[2], 250, note="Өткен семестр (қазіргіге саналмайды)"),
        ])
        session.commit()
        print("Тест деректері енгізілді: 2 пайдаланушы, 4 түр, 6 студент, 6 жазба.")
