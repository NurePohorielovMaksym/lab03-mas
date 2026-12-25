"""Готові відповіді агентів для тестів."""
REQUEST = '<html><body><img src="logo.png"><div onclick="go()">Далі</div></body></html>'

# Унікальні фрагменти інструкцій, за якими підмінна модель впізнає агентів
PERCEIVABLE = "You are the perceivable auditor"
OPERABLE = "You are the operable auditor"
UNDERSTANDABLE = "You are the understandable auditor"
WRITER = "You are the report writer"
CRITIC = "You are the accessibility lead"


def violation(criterion: str, element: str = '<img src="logo.png">') -> dict:
    return {"criterion": criterion, "element": element, "problem": "немає alt",
            "fix": "додати alt", "severity": "serious"}


def report(*criteria: str) -> dict:
    return {"summary": "Екран має порушення.", "violations": [violation(c) for c in criteria]}


AUDIT_1 = {"violations": [violation("1.1.1")]}
AUDIT_2 = {"violations": [violation("2.1.1", '<div onclick="go()">Далі</div>')]}
AUDIT_3 = {"violations": [violation("3.1.1", "<html>")]}
GOOD = report("1.1.1", "2.1.1", "3.1.1")
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["уточни виправлення для div"]}


def script(writer: list, critic: list) -> dict:
    return {PERCEIVABLE: [AUDIT_1], OPERABLE: [AUDIT_2], UNDERSTANDABLE: [AUDIT_3],
            WRITER: list(writer), CRITIC: list(critic)}
